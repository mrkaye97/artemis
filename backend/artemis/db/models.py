from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID as PythonUUID

from sqlalchemy import DDL, BigInteger, CheckConstraint, Computed
from sqlalchemy import Enum as EnumColumn
from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from artemis.db.database import Base


class ApplicationStatus(Enum):
    EXCLUDED = "Excluded"
    SAVED = "Saved"
    APPLIED = "Applied"
    INTERVIEWING = "Interviewing"
    GHOSTED = "Ghosted"
    REJECTED = "Rejected"
    OFFER_RECEIVED = "Offer Received"
    OFFER_ACCEPTED = "Offer Accepted"
    OFFER_DECLINED = "Offer Declined"
    WITHDREW = "Withdrew"


class PreferenceFavoriteIgnore(Enum):
    FAVORITED = "FAVORITED"
    EXCLUDED = "EXCLUDED"


class ATS(Enum):
    ASHBY = "ASHBY"
    GREENHOUSE = "GREENHOUSE"
    LEVER = "LEVER"


class BaseArtemisColumnsMixin(object):
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(),
        nullable=False,
        server_default=func.now(),
        server_onupdate=func.now(),
        onupdate=lambda: datetime.now(tz=timezone.utc),
    )


class ArtemisColumnsMixin(BaseArtemisColumnsMixin):
    id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        index=True,
        nullable=False,
        unique=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )


class User(Base, ArtemisColumnsMixin):
    __tablename__ = "user"

    first_name: Mapped[str] = mapped_column(String(128), nullable=False)

    email: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )

    preferences__minimum_salary: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default="0", nullable=False
    )

    preferences__minimum_years_of_experience: Mapped[int] = mapped_column(
        nullable=False, default=0, server_default="0"
    )

    preferences__maximum_years_of_experience: Mapped[int] = mapped_column(
        nullable=False,
        default=100,
        server_default="100",
    )

    preferences__company = relationship(
        "CompanyPreference", back_populates="user", cascade="all, delete"
    )

    preferences__work_environment = relationship(
        "WorkEnvironmentPreference", back_populates="user"
    )
    preferences__employment_type = relationship(
        "EmploymentTypePreference", back_populates="user"
    )
    preferences__job_title = relationship("JobTitlePreference", back_populates="user")
    preferences__country = relationship("CountryPreference", back_populates="user")
    preferences__city = relationship("CityPreference", back_populates="user")
    preferences__geo_subdivision = relationship(
        "GeoSubdivisionPreference", back_populates="user"
    )

    preferences__keyword = relationship("KeywordPreference", back_populates="user")

    user_password = relationship(
        "UserPassword", back_populates="user", cascade="all, delete"
    )
    application = relationship(
        "Application", back_populates="user", cascade="all, delete"
    )


class UserPassword(Base, BaseArtemisColumnsMixin):
    __tablename__ = "user_password"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )

    password_hash: Mapped[str] = mapped_column(nullable=False)
    needs_rehash: Mapped[bool] = mapped_column(
        nullable=False, default=True, server_default="true"
    )

    user = relationship("User", back_populates="user_password", cascade="all, delete")

    PrimaryKeyConstraint(user_id)


class Company(Base, ArtemisColumnsMixin):
    __tablename__ = "company"
    __table_args__ = (
        CheckConstraint(
            "RIGHT(site_url, 1) <> '/'",
            name="company_site_url_check_no_trailing_slash",
        ),
        Index(
            "ix_company_name",
            "name",
            postgresql_using="gin",
            postgresql_ops={
                "name": "gin_trgm_ops",
            },
        ),
    )

    name: Mapped[str] = mapped_column(String(128), index=False, nullable=False)

    ats_name: Mapped[ATS] = mapped_column(EnumColumn(ATS), nullable=False)
    ats_api_url: Mapped[str] = mapped_column(Text(), nullable=False, unique=True)
    site_url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)
    board_url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)

    ats_is_incorrect: Mapped[bool] = mapped_column(
        nullable=False, default=False, server_default="false"
    )

    description: Mapped[str | None] = mapped_column(Text())

    last_ats_extraction_response_content_hash: Mapped[str | None] = mapped_column(
        String(128), unique=False
    )

    favicon_external_key: Mapped[str | None] = mapped_column(Text())

    posting = relationship("Posting", back_populates="company", cascade="all, delete")

    preferences__company = relationship(
        "CompanyPreference", back_populates="company", cascade="all, delete"
    )


class City(Base, ArtemisColumnsMixin):
    __tablename__ = "city"
    __table_args__ = (
        Index(
            "ix_city_haversine_bounding_box",
            "latitude",
            "longitude",
            "population",
        ),
    )

    name: Mapped[str] = mapped_column(String(2048), nullable=False)

    ## todo: use parade's postgis thingy for this
    latitude: Mapped[float | None] = mapped_column()
    longitude: Mapped[float | None] = mapped_column()
    population: Mapped[int | None] = mapped_column()

    country_id: Mapped[PythonUUID | None] = mapped_column(
        ForeignKey("country.id"), nullable=False
    )
    geo_subdivision_id: Mapped[PythonUUID | None] = mapped_column(
        ForeignKey("geo_subdivision.id")
    )

    UniqueConstraint(name, geo_subdivision_id, country_id)

    posting = relationship("Posting", back_populates="city", cascade="all, delete")

    country = relationship("Country", back_populates="city", cascade="all, delete")
    geo_subdivision = relationship(
        "GeoSubdivision", back_populates="city", cascade="all, delete"
    )

    preferences__city = relationship("CityPreference", back_populates="city")


class Country(Base, ArtemisColumnsMixin):
    __tablename__ = "country"

    name: Mapped[str] = mapped_column(
        String(512), index=True, nullable=False, unique=True
    )
    iso2: Mapped[str] = mapped_column(String(2), nullable=False)
    iso3: Mapped[str] = mapped_column(String(3), nullable=False)

    city = relationship("City", back_populates="country", cascade="all, delete")
    geo_subdivision = relationship(
        "GeoSubdivision", back_populates="country", cascade="all, delete"
    )

    posting = relationship("Posting", back_populates="country", cascade="all, delete")

    preferences__country = relationship("CountryPreference", back_populates="country")


class GeoSubdivision(Base, ArtemisColumnsMixin):
    __tablename__ = "geo_subdivision"

    name: Mapped[str] = mapped_column(String(2048), nullable=False)

    country_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("country.id"), nullable=False
    )

    UniqueConstraint(name, country_id)

    city = relationship("City", back_populates="geo_subdivision", cascade="all, delete")
    posting = relationship(
        "Posting", back_populates="geo_subdivision", cascade="all, delete"
    )
    country = relationship("Country", back_populates="geo_subdivision")

    preferences__geo_subdivision = relationship(
        "GeoSubdivisionPreference", back_populates="geo_subdivision"
    )


class Posting(Base, ArtemisColumnsMixin):
    __tablename__ = "posting"
    __table_args__ = (
        Index(
            "ix_posting_search",
            "country_id",
            "job_title_synonym_id",
            "employment_type_id",
            "work_environment_id",
            "company_id",
            "last_opened_at",
        ),
        Index(
            "ix_posting_content_search",
            "content_search_vector",
            postgresql_using="gin",
        ),
        PrimaryKeyConstraint("id", "is_open", "last_opened_at", name="posting_pk"),
        UniqueConstraint("link_href", "company_id", "is_open", "last_opened_at"),
        {"postgresql_partition_by": "LIST (is_open)"},
    )

    id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=False,
        index=True,
        nullable=False,
        unique=False,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )

    created_at: Mapped[datetime] = mapped_column(
        default=func.now(),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(),
        nullable=False,
        server_default=func.now(),
        server_onupdate=func.now(),
        onupdate=lambda: datetime.now(tz=timezone.utc),
    )

    company_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("company.id", ondelete="CASCADE")
    )

    link_text: Mapped[str] = mapped_column(String(2048), nullable=False)
    link_href: Mapped[str] = mapped_column(String(2048), nullable=False)

    content__html: Mapped[str | None] = mapped_column(Text())
    content__text: Mapped[str | None] = mapped_column(Text())

    ## Posting Attributes
    city_id: Mapped[PythonUUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("city.id")
    )
    country_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("country.id"), nullable=False
    )
    geo_subdivision_id: Mapped[PythonUUID | None] = mapped_column(
        ForeignKey("geo_subdivision.id"), index=True
    )

    city__freetext: Mapped[str | None] = mapped_column(String(2048))
    country__freetext: Mapped[str | None] = mapped_column(String(2048))

    years_of_experience: Mapped[int | None] = mapped_column()

    work_environment_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("work_environment.id"), nullable=False
    )

    employment_type_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employment_type.id"), nullable=False
    )

    job_title_synonym_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_title_synonym.id"),
        nullable=False,
    )

    salary__minimum: Mapped[int | None] = mapped_column()
    salary__maximum: Mapped[int | None] = mapped_column()

    is_open: Mapped[bool] = mapped_column(nullable=False)

    last_opened_at: Mapped[datetime] = mapped_column(
        default=func.now(),
        nullable=False,
        server_default=func.now(),
    )
    last_closed_at: Mapped[datetime | None] = mapped_column()

    raw_content_hash: Mapped[str | None] = mapped_column(String(128))

    content_search_vector: Mapped[TSVECTOR] = mapped_column(
        TSVECTOR,
        Computed(
            """
            setweight(
                to_tsvector('english', clean_text_for_search(coalesce(link_text, ''))),
                'A'
            ) ||
            setweight(
                to_tsvector('english', clean_text_for_search(coalesce(content__text, ''))),
                'B'
            )
            """,
            persisted=True,
        ),
    )

    company = relationship("Company", back_populates="posting")
    city = relationship("City", back_populates="posting")
    country = relationship("Country", back_populates="posting")
    geo_subdivision = relationship("GeoSubdivision", back_populates="posting")
    work_environment = relationship("WorkEnvironment", back_populates="posting")
    employment_type = relationship("EmploymentType", back_populates="posting")

    job_title_synonym = relationship("JobTitleSynonym", back_populates="posting")

    application = relationship(
        "Application", back_populates="posting", cascade="all, delete"
    )


@event.listens_for(Posting.__table__, "after_create")
def create_partitions(_target: Any, connection: Connection, **_kw: Any) -> None:
    connection.execute(
        DDL(  # type: ignore
            """
            CREATE TABLE IF NOT EXISTS posting_true
                PARTITION OF posting
                FOR VALUES IN (TRUE)
                PARTITION BY RANGE (last_opened_at)
            """
        )
    )

    connection.execute(
        DDL(  # type: ignore
            """
        CREATE TABLE IF NOT EXISTS posting_false
            PARTITION OF posting
            FOR VALUES IN (FALSE)
            PARTITION BY RANGE (last_opened_at)
    """
        )
    )

    connection.execute(
        DDL(  # type: ignore
            """
        CREATE TABLE IF NOT EXISTS posting_true_2024_01
            PARTITION OF posting_true
            FOR VALUES FROM ('2024-01-01') TO ('2024-02-01')
    """
        )
    )


class CompanyPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__company"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("company.id", ondelete="CASCADE"), nullable=False
    )

    status: Mapped[PreferenceFavoriteIgnore] = mapped_column(
        EnumColumn(PreferenceFavoriteIgnore), nullable=False
    )

    PrimaryKeyConstraint(user_id, company_id)

    user = relationship("User", back_populates="preferences__company")
    company = relationship("Company", back_populates="preferences__company")


class KeywordPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__keyword"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), nullable=False
    )
    keyword: Mapped[str] = mapped_column(String(256), nullable=False)

    status: Mapped[PreferenceFavoriteIgnore] = mapped_column(
        EnumColumn(PreferenceFavoriteIgnore), nullable=False
    )

    PrimaryKeyConstraint(user_id, keyword)

    user = relationship("User", back_populates="preferences__keyword")


class WorkEnvironment(Base, ArtemisColumnsMixin):
    __tablename__ = "work_environment"

    name: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)

    preferences__work_environment = relationship(
        "WorkEnvironmentPreference", back_populates="work_environment"
    )
    posting = relationship("Posting", back_populates="work_environment")


class WorkEnvironmentPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__work_environment"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    work_environment_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("work_environment.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__work_environment")
    work_environment = relationship(
        "WorkEnvironment", back_populates="preferences__work_environment"
    )

    PrimaryKeyConstraint(user_id, work_environment_id)


class EmploymentType(Base, ArtemisColumnsMixin):
    __tablename__ = "employment_type"

    name: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)

    preferences__employment_type = relationship(
        "EmploymentTypePreference", back_populates="employment_type"
    )
    posting = relationship("Posting", back_populates="employment_type")


class EmploymentTypePreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__employment_type"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    employment_type_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employment_type.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__employment_type")
    employment_type = relationship(
        "EmploymentType", back_populates="preferences__employment_type"
    )

    PrimaryKeyConstraint(user_id, employment_type_id)


class JobField(Base, ArtemisColumnsMixin):
    __tablename__ = "job_field"

    name: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)


class JobTitle(Base, ArtemisColumnsMixin):
    __tablename__ = "job_title"

    name: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)
    job_field_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_field.id"), index=True, nullable=False
    )

    preferences__job_title = relationship(
        "JobTitlePreference", back_populates="job_title"
    )
    job_title_synonym = relationship("JobTitleSynonym", back_populates="job_title")


class JobTitleSynonym(Base, ArtemisColumnsMixin):
    __tablename__ = "job_title_synonym"

    name: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)

    job_title_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_title.id"), index=True, nullable=False
    )

    job_title = relationship("JobTitle", back_populates="job_title_synonym")
    posting = relationship("Posting", back_populates="job_title_synonym")


class JobTitlePreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__job_title"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    job_title_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_title.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__job_title")
    job_title = relationship("JobTitle", back_populates="preferences__job_title")

    PrimaryKeyConstraint(user_id, job_title_id)


class CountryPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__country"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    country_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("country.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__country")
    country = relationship("Country", back_populates="preferences__country")

    PrimaryKeyConstraint(user_id, country_id)


class CityPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__city"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    city_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("city.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__city")
    city = relationship("City", back_populates="preferences__city")

    PrimaryKeyConstraint(user_id, city_id)


class GeoSubdivisionPreference(Base, BaseArtemisColumnsMixin):
    __tablename__ = "preferences__geo_subdivision"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False
    )
    geo_subdivision_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_subdivision.id"), nullable=False
    )

    user = relationship("User", back_populates="preferences__geo_subdivision")
    geo_subdivision = relationship(
        "GeoSubdivision",
        back_populates="preferences__geo_subdivision",
        cascade="all, delete",
    )

    PrimaryKeyConstraint(user_id, geo_subdivision_id)


class Application(Base, BaseArtemisColumnsMixin):
    __tablename__ = "application"

    user_id: Mapped[PythonUUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), nullable=False
    )
    posting_id: Mapped[PythonUUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    posting_is_open: Mapped[bool] = mapped_column(nullable=False)
    posting_last_opened_at: Mapped[datetime] = mapped_column(nullable=False)

    status: Mapped[ApplicationStatus] = mapped_column(
        EnumColumn(
            ApplicationStatus, name="application_status_enum", create_type=False
        ),
        nullable=False,
    )

    __table_args__ = (
        PrimaryKeyConstraint(
            "user_id", "posting_id", "posting_is_open", "posting_last_opened_at"
        ),
        ForeignKeyConstraint(
            ["posting_id", "posting_is_open", "posting_last_opened_at"],
            ["posting.id", "posting.is_open", "posting.last_opened_at"],
            ondelete="CASCADE",
        ),
    )

    user = relationship("User", back_populates="application")
    posting = relationship(
        "Posting",
        back_populates="application",
        foreign_keys=[posting_id, posting_is_open, posting_last_opened_at],
    )
