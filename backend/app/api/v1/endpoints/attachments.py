from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from minio import Minio

from app.core.database import get_db
from app.core.config import settings
from app.models.attachment import EmailAttachment
from app.schemas.attachment import AttachmentRead

router = APIRouter()

minio_client = Minio(
    settings.minio_endpoint,
    access_key=settings.minio_access_key,
    secret_key=settings.minio_secret_key,
    secure=False,
)


@router.get("/emails/{email_id}/attachments", response_model=list[AttachmentRead])
async def list_attachments(email_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(EmailAttachment).where(EmailAttachment.email_id == email_id)
    )
    return result.scalars().all()


@router.get("/attachments/{attachment_id}/download")
async def download_attachment(attachment_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(EmailAttachment).where(EmailAttachment.id == attachment_id)
    )
    attachment = result.scalar_one_or_none()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    url = minio_client.presigned_get_object(attachment.bucket, attachment.object_key)
    return RedirectResponse(url=url)
