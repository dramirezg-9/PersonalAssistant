from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.process import Process
from app.schemas.process import ProcessRead, ProcessUpdate

router = APIRouter()


@router.get("/", response_model=list[ProcessRead])
async def list_processes(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Process).order_by(Process.name))
    return result.scalars().all()


@router.patch("/{name}", response_model=ProcessRead)
async def toggle_process(name: str, body: ProcessUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Process).where(Process.name == name))
    process = result.scalar_one_or_none()
    if not process:
        raise HTTPException(status_code=404, detail=f"Process '{name}' not found")
    process.enabled = body.enabled
    await db.commit()
    await db.refresh(process)
    return process
