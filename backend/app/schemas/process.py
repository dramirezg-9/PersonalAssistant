from pydantic import BaseModel
from uuid import UUID


class ProcessRead(BaseModel):
    id: UUID
    name: str
    enabled: bool

    class Config:
        from_attributes = True


class ProcessUpdate(BaseModel):
    enabled: bool
