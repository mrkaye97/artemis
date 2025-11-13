from datetime import datetime
from uuid import UUID

from artemis.db.models import ApplicationStatus
from artemis.types.shared import BaseModel


class Application(BaseModel):
    posting_id: UUID
    user_id: UUID
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime
