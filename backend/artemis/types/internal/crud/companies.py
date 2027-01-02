import re
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse
from uuid import UUID

from pydantic import field_validator, model_validator

from artemis.db.models import ATS
from artemis.types.shared import BaseModel

if TYPE_CHECKING:
    from artemis.services.ats import ATS as ATSType


class Company(BaseModel):
    id: UUID

    name: str
    site_url: str

    description: str | None

    is_favorite: bool | None
    is_ignored: bool | None

    favicon_external_key: str | None = None


class RawCompanyToIngest(BaseModel):
    name: str

    ats_name: ATS
    site_url: str

    ats_api_url: str

    board_url: str

    description: str | None = None

    @model_validator(mode="before")
    @classmethod
    def parse_ats(cls, values: dict[str, Any]) -> dict[str, Any]:
        ats = values.get("ats")
        if ats:
            return values

        from artemis.services.ats import infer_ats_from_board_url

        inferred_ats = infer_ats_from_board_url(values.get("board_url", ""))

        if not inferred_ats:
            raise ValueError(
                "ATS must be provided either directly or be inferable from the board URL"
            )

        values["ats"] = inferred_ats(values.get("ats_api_url", "")).ats

        return values


class CompanyBase(RawCompanyToIngest):
    last_ats_extraction_response_content_hash: str | None = None

    favicon_external_key: str | None = None

    @field_validator("name")
    @classmethod
    def parse_name(cls, v: str) -> str:
        return v.strip()

    @field_validator("site_url")
    @classmethod
    def parse_site_url(cls, v: str) -> str:
        parsed = urlparse(v)

        netloc = parsed.netloc.rstrip("/").replace("www.", "")

        url = "https://" + netloc + parsed.path
        url = url.rstrip("/")

        url_after_reconstruction = urlparse(url)

        if url_after_reconstruction.scheme != "https":
            raise ValueError("Site URL must be HTTPS")

        if url_after_reconstruction.params:
            raise ValueError("Site URL must not contain params")

        if url_after_reconstruction.query:
            raise ValueError("Site URL must not contain a query")

        if url_after_reconstruction.fragment:
            raise ValueError("Site URL must not contain a fragment")

        if "www." in url_after_reconstruction.netloc:
            raise ValueError("Site URL must not contain www.")

        return url

    @field_validator("ats_api_url")
    @classmethod
    def assert_correctly_formatted_ats_api_url(cls, v: str) -> str:
        import artemis.services.ats as ats

        for system in ats.AvailableATSSystems:
            ats_instance = system.value("https://foo.com/jobs")

            pattern = re.compile(
                ats_instance.get_api_url_constructor().replace("{}", "(.*)")
            )
            if bool(pattern.match(v)):
                return v

        raise ValueError(
            "ATS API URL must match one of the `api_url_constructor` patterns in the ATSes defined."
        )


class CompanyCreate(CompanyBase):
    pass


class CompanyDoNotUseOnFrontEnd(CompanyBase):
    id: UUID

    @property
    def ats(self) -> "ATSType":
        from artemis.services.ats import infer_ats_from_name

        ats_type = infer_ats_from_name(self.ats_name.value)

        if not ats_type:
            raise ValueError(f"Could not infer ATS from name: {self.ats_name.value}")

        return ats_type(self.ats_api_url)


class CompanyUpdate(BaseModel):
    name: str | None = None
    site_url: str | None = None
    ats_name: ATS | None = None
    ats_api_url: str | None = None
    board_url: str | None = None
    description: str | None = None
    ats_is_incorrect: bool | None = None
    favicon_external_key: str | None = None
