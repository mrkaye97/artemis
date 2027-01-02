from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

FRONTEND_DIRECTORY = Path(__file__).parent.parent / "static"


class FrontendFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as e:
            if e.status_code != 404 or path.startswith(("api/", "assets/")):
                raise

            response = await super().get_response("index.html", scope)

        # Without this, browsers can reuse an old index.html after a deploy,
        # which points at asset files that no longer exist.
        response.headers["Cache-Control"] = "no-cache"

        return response
