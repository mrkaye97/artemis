from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class TokenData(BaseModel):
    user_id: UUID | None
    expires_at: datetime | None


class Token(BaseModel):
    access_token: str
    token_type: str


class UserRegistration(BaseModel):
    first_name: str
    email: str
    password: str
