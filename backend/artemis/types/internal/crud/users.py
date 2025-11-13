from datetime import datetime
from uuid import UUID

from artemis.types.shared import BaseModel


class User(BaseModel):
    id: UUID

    email: str

    preferences__minimum_years_of_experience: int
    preferences__maximum_years_of_experience: int

    first_name: str | None

    preferences__minimum_salary: int | None

    created_at: datetime


class UserUpdate(BaseModel):
    preferences__minimum_years_of_experience: int | None = None
    preferences__maximum_years_of_experience: int | None = None

    first_name: str | None = None

    preferences__minimum_salary: int | None = None
