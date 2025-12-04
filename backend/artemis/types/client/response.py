from artemis.types.internal.crud.applications import Application as Application
from artemis.types.internal.crud.applications import (
    ApplicationPostingTuple as ApplicationPostingTuple,
)
from artemis.types.internal.crud.companies import Company as Company
from artemis.types.internal.crud.postings import PostingResponse as PostingResponse
from artemis.types.internal.crud.preferences import AllPreferences as AllPreferences
from artemis.types.internal.crud.preferences import City as City
from artemis.types.internal.crud.preferences import CityPreference as CityPreference
from artemis.types.internal.crud.preferences import (
    CompanyPreference as CompanyPreference,
)
from artemis.types.internal.crud.preferences import Country as Country
from artemis.types.internal.crud.preferences import (
    CountryPreference as CountryPreference,
)
from artemis.types.internal.crud.preferences import EmploymentType as EmploymentType
from artemis.types.internal.crud.preferences import (
    EmploymentTypePreference as EmploymentTypePreference,
)
from artemis.types.internal.crud.preferences import GeoSubdivision as GeoSubdivision
from artemis.types.internal.crud.preferences import (
    GeoSubdivisionPreference as GeoSubdivisionPreference,
)
from artemis.types.internal.crud.preferences import JobField as JobField
from artemis.types.internal.crud.preferences import JobTitle as JobTitle
from artemis.types.internal.crud.preferences import (
    JobTitlePreference as JobTitlePreference,
)
from artemis.types.internal.crud.preferences import (
    KeywordPreference as KeywordPreference,
)
from artemis.types.internal.crud.preferences import WorkEnvironment as WorkEnvironment
from artemis.types.internal.crud.preferences import (
    WorkEnvironmentPreference as WorkEnvironmentPreference,
)
from artemis.types.internal.crud.users import User as User
from artemis.types.shared import BaseModel


class CustomResponseMessage(BaseModel):
    message: str
    status: int
