import asyncio
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import text

from orchestrator.config import settings
from orchestrator.graphs.email_graph import email_graph


engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def fetch_email(email_id: str) -> dict | None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("SELECT subject, sender, body FROM emails WHERE id = :id"),
            {"id": email_id},
        )
        row = result.fetchone()
        if not row:
            return None
        return {"subject": row.subject, "sender": row.sender, "body": row.body}


async def is_process_enabled(name: str) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("SELECT enabled FROM processes WHERE name = :name"),
            {"name": name},
        )
        row = result.fetchone()
        if not row:
            return False
        return row.enabled


async def mark_processed(email_id: str, classification: str | None) -> None:
    async with AsyncSessionLocal() as session:
        await session.execute(
            text(
                "UPDATE emails SET processed = true, classification = :classification "
                "WHERE id = :id"
            ),
            {"id": email_id, "classification": classification},
        )
        await session.commit()


async def process_queue(redis: aioredis.Redis):
    print("Orchestrator started, waiting for emails...")
    while True:
        _, email_id = await redis.blpop(settings.redis_email_queue)
        email_id = email_id.decode()

        email = await fetch_email(email_id)
        if not email:
            print(f"Email {email_id} not found in DB, skipping.")
            continue

        classification_enabled = await is_process_enabled("email_classification")

        print(f"Processing [{email_id}]: {email['subject']} "
              f"(classification={'on' if classification_enabled else 'off'})")

        state = {
            "email_id": email_id,
            "subject": email["subject"] or "",
            "sender": email["sender"] or "",
            "body": email["body"] or "",
            "classification_enabled": classification_enabled,
            "action": None,
        }

        result = await asyncio.to_thread(email_graph.invoke, state)
        await mark_processed(email_id, result["action"])
        print(f"Done [{email_id}]: classification={result['action']}")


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
    redis = await wait_for_redis()
    await process_queue(redis)


if __name__ == "__main__":
    asyncio.run(main())
