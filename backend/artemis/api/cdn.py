import aiohttp
from fastapi import APIRouter, Response

router = APIRouter(prefix="/api")


@router.get("/cdn/{bucket}/{path:path}")
async def proxy_cdn(bucket: str, path: str) -> Response:
    async with aiohttp.ClientSession() as session:
        async with session.get(f"http://minio:9000/{bucket}/{path}") as resp:
            return Response(
                content=await resp.read(),
                media_type=resp.headers.get("content-type"),
                status_code=resp.status,
            )
