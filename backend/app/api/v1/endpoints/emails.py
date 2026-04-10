from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.email import Email
from app.schemas.email import EmailRead

router = APIRouter()


@router.get("/", response_model=list[EmailRead])
async def list_emails(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Email).order_by(Email.received_at.desc()))
    return result.scalars().all()


@router.get("/{email_id}", response_model=EmailRead)
async def get_email(email_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Email).where(Email.id == email_id))
    return result.scalar_one()
