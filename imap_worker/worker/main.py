import asyncio
import imaplib
import uuid
import email as email_lib
from email.header import decode_header
from email.utils import parsedate_to_datetime
from datetime import datetime
from io import BytesIO

import redis.asyncio as aioredis
from minio import Minio
from minio.error import S3Error
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import text

from worker.config import settings


engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

minio_client = Minio(
    settings.minio_endpoint,
    access_key=settings.minio_access_key,
    secret_key=settings.minio_secret_key,
    secure=False,
)


def ensure_bucket():
    import time
    while True:
        try:
            if not minio_client.bucket_exists(settings.minio_bucket):
                minio_client.make_bucket(settings.minio_bucket)
                print(f"Created MinIO bucket: {settings.minio_bucket}")
            else:
                print(f"MinIO bucket '{settings.minio_bucket}' ready.")
            return
        except Exception as e:
            print(f"Waiting for MinIO: {e}")
            time.sleep(2)


def decode_str(value: str | bytes, charset: str | None = None) -> str:
    if isinstance(value, bytes):
        return value.decode(charset or "utf-8", errors="replace")
    return value


def parse_email(raw: bytes) -> tuple[dict, list[dict]]:
    msg = email_lib.message_from_bytes(raw)

    subject_parts = decode_header(msg.get("Subject", ""))
    subject = "".join(decode_str(part, enc) for part, enc in subject_parts)

    received_at = datetime.utcnow()
    raw_date = msg.get("Date")
    if raw_date:
        try:
            received_at = parsedate_to_datetime(raw_date).replace(tzinfo=None)
        except Exception:
            pass

    metadata = {
        "message_id": msg.get("Message-ID", ""),
        "subject": subject,
        "sender": msg.get("From", ""),
        "recipient": msg.get("To", ""),
        "body": "",
        "received_at": received_at,
    }

    attachments = []

    for part in msg.walk():
        content_type = part.get_content_type()
        disposition = part.get_content_disposition()

        if content_type == "text/plain" and disposition != "attachment":
            if not metadata["body"]:
                metadata["body"] = decode_str(
                    part.get_payload(decode=True),
                    part.get_content_charset(),
                )
        elif disposition in ("attachment", "inline") or part.get_filename():
            raw_filename = part.get_filename() or f"attachment_{uuid.uuid4().hex}"
            decoded = decode_header(raw_filename)
            filename = "".join(decode_str(p, enc) for p, enc in decoded)
            data = part.get_payload(decode=True)
            if data:
                attachments.append({
                    "filename": filename,
                    "content_type": content_type,
                    "data": data,
                })

    return metadata, attachments


BATCH_SIZE = 100
SOCKET_TIMEOUT = 60


def connect_imap() -> imaplib.IMAP4:
    imaplib.IMAP4.debug = 0
    if settings.imap_starttls:
        client = imaplib.IMAP4(settings.imap_host, settings.imap_port)
        client.sock.settimeout(SOCKET_TIMEOUT)
        client.starttls()
    else:
        client = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
        client.sock.settimeout(SOCKET_TIMEOUT)
    client.login(settings.imap_user, settings.imap_password)
    client.select("INBOX")
    return client


def fetch_batch(client: imaplib.IMAP4) -> list[tuple[bytes, bytes]]:
    """Fetch up to BATCH_SIZE unseen messages per call."""
    _, data = client.search(None, "UNSEEN")
    uids = data[0].split()
    if not uids:
        return []
    print(f"Total unseen on server: {len(uids)}, fetching next {min(BATCH_SIZE, len(uids))}.")
    results = []
    for uid in uids[:BATCH_SIZE]:
        try:
            _, msg_data = client.fetch(uid, "(RFC822)")
            if msg_data and msg_data[0]:
                raw = msg_data[0][1]
                results.append((uid, raw))
        except Exception as e:
            print(f"Fetch failed for uid {uid}: {e}")
    return results


async def save_email_record(metadata: dict) -> uuid.UUID | None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("SELECT id FROM emails WHERE message_id = :mid"),
            {"mid": metadata["message_id"]},
        )
        if result.fetchone():
            return None

        email_id = uuid.uuid4()
        await session.execute(
            text(
                "INSERT INTO emails (id, message_id, subject, sender, recipient, body, received_at, processed) "
                "VALUES (:id, :message_id, :subject, :sender, :recipient, :body, :received_at, false)"
            ),
            {
                "id": email_id,
                "message_id": metadata["message_id"],
                "subject": metadata["subject"],
                "sender": metadata["sender"],
                "recipient": metadata["recipient"],
                "body": metadata["body"],
                "received_at": metadata["received_at"],
            },
        )
        await session.commit()
        return email_id


async def save_attachments(email_id: uuid.UUID, attachments: list[dict]):
    async with AsyncSessionLocal() as session:
        for att in attachments:
            object_key = f"emails/{email_id}/{att['filename']}"
            try:
                minio_client.put_object(
                    settings.minio_bucket,
                    object_key,
                    BytesIO(att["data"]),
                    length=len(att["data"]),
                    content_type=att["content_type"] or "application/octet-stream",
                )
            except S3Error as e:
                print(f"MinIO upload failed for {att['filename']}: {e}, skipping.")
                continue

            await session.execute(
                text(
                    "INSERT INTO email_attachments "
                    "(id, email_id, filename, content_type, size, object_key, bucket) "
                    "VALUES (:id, :email_id, :filename, :content_type, :size, :object_key, :bucket)"
                ),
                {
                    "id": uuid.uuid4(),
                    "email_id": email_id,
                    "filename": att["filename"],
                    "content_type": att["content_type"],
                    "size": len(att["data"]),
                    "object_key": object_key,
                    "bucket": settings.minio_bucket,
                },
            )
        await session.commit()


async def process_unseen(client: imaplib.IMAP4, redis: aioredis.Redis):
    emails = await asyncio.to_thread(fetch_batch, client)
    for uid, raw in emails:
        try:
            metadata, attachments = parse_email(raw)
            if not metadata["message_id"]:
                print(f"Email uid {uid} has no Message-ID, skipping.")
                continue

            email_id = await save_email_record(metadata)
            if email_id is None:
                print(f"Already stored, skipping: {metadata['subject']}")
                continue

            if attachments:
                await save_attachments(email_id, attachments)

            await redis.rpush(settings.redis_email_queue, str(email_id))
            print(f"Stored and queued [{email_id}]: {metadata['subject']} ({len(attachments)} attachment(s))")
        except Exception as e:
            print(f"Error processing uid {uid}: {e}")


async def poll_loop(redis: aioredis.Redis):
    print("Connecting to IMAP server...")
    client = await asyncio.to_thread(connect_imap)
    print("IMAP worker started (polling every 30s).")

    while True:
        print("Polling for unseen emails...")
        try:
            await process_unseen(client, redis)
        except imaplib.IMAP4.abort:
            print("IMAP connection lost, reconnecting...")
            client = await asyncio.to_thread(connect_imap)
        except Exception as e:
            print(f"Poll error: {e}")
        print(f"Poll done. Next poll in {settings.poll_interval}s.")
        await asyncio.sleep(settings.poll_interval)


async def wait_for_redis() -> aioredis.Redis:
    redis = aioredis.from_url(settings.redis_url)
    while True:
        try:
            await redis.ping()
            print("Redis connection established.")
            return redis
        except Exception:
            print("Waiting for Redis...")
            await asyncio.sleep(2)


async def main():
    ensure_bucket()
    redis = await wait_for_redis()
    await poll_loop(redis)


if __name__ == "__main__":
    asyncio.run(main())
