from pydantic import BaseModel
from datetime import datetime
from uuid import UUID


class EmailBase(BaseModel):
    message_id: str
    subject: str | None
    sender: str | None
    recipient: str | None
    body: str | None


class EmailCreate(EmailBase):
    pass


class EmailRead(EmailBase):
    id: UUID
    received_at: datetime
    processed: bool
    classification: str | None

    class Config:
        from_attributes = True
