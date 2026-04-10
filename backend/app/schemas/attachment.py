from pydantic import BaseModel
from uuid import UUID


class AttachmentRead(BaseModel):
    id: UUID
    email_id: UUID
    filename: str
    content_type: str | None
    size: int | None
    object_key: str
    bucket: str

    class Config:
        from_attributes = True
