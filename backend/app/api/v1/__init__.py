from fastapi import APIRouter
from app.api.v1.endpoints import emails, processes, attachments

router = APIRouter()
router.include_router(emails.router, prefix="/emails", tags=["emails"])
router.include_router(processes.router, prefix="/processes", tags=["processes"])
router.include_router(attachments.router, tags=["attachments"])
