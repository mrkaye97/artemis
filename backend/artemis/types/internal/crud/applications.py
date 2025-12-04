from datetime import datetime
from uuid import UUID

from artemis.db.models import ApplicationStatus
from artemis.types.internal.crud.postings import PostingWithCompany
from artemis.types.shared import BaseModel


class Application(BaseModel):
    posting_id: UUID
    user_id: UUID
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime


class ApplicationPostingTuple(BaseModel):
    application: Application
    posting: PostingWithCompany
