from typing import Any, cast

import aioboto3  # type: ignore
from aiobotocore.client import BaseClient  # type: ignore

from artemis.config import settings


class S3Service:
    async def create_client(self) -> BaseClient:
        return aioboto3.Session().client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id.get_secret_value(),
            aws_secret_access_key=settings.aws_secret_access_key.get_secret_value(),
            region_name=settings.aws_default_region,
            endpoint_url=settings.aws_endpoint_url,
        )

    async def get_object(self, key: str) -> bytes:
        async with await self.create_client() as aioclient:
            response = await aioclient.get_object(Bucket=settings.s3_bucket, Key=key)
            return cast(bytes, await response.get("Body").read())

    async def put_object(self, body: str, key: str, **kwargs: Any) -> None:
        async with await self.create_client() as aioclient:
            await aioclient.put_object(
                Body=body, Bucket=settings.s3_bucket, Key=key, **kwargs
            )

    async def stream_object(self, body: bytes, key: str, **kwargs: Any) -> None:
        async with await self.create_client() as aioclient:
            await aioclient.put_object(
                Body=body, Bucket=settings.s3_bucket, Key=key, **kwargs
            )
