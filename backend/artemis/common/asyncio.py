import asyncio
from collections import OrderedDict
from functools import wraps
from typing import Awaitable, Callable, Coroutine, Generic, ParamSpec, TypeVar, overload

from sqlalchemy.ext.asyncio.session import AsyncSession

from artemis.config import settings

T = TypeVar("T")
P = ParamSpec("P")
R = TypeVar("R")


async def gather_max_concurrency(
    *tasks: Coroutine[None, None, T],
    max_concurrency: int,
) -> list[T]:
    """asyncio.gather with cap on subtasks executing at once."""
    sem = asyncio.Semaphore(max_concurrency)

    async def task_wrapper(task: Coroutine[None, None, T]) -> T:
        async with sem:
            return await task

    return await asyncio.gather(
        *(task_wrapper(task) for task in tasks),
        return_exceptions=False,
    )


@overload
def with_retry(
    max_retries: int = 3,
    backoff: float = 1.0,
    max_delay: float = 60.0,
    *,
    fallback_return_value: None = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R | None]]]:
    ...


@overload
def with_retry(
    max_retries: int = 3,
    backoff: float = 1.0,
    max_delay: float = 60.0,
    *,
    fallback_return_value: R,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    ...


def with_retry(
    max_retries: int = 3,
    backoff: float = 1.0,
    max_delay: float = 60.0,
    *,
    fallback_return_value: R | None = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R | None]]]:
    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R | None]]:
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R | None:
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception:
                    if attempt == max_retries:
                        return fallback_return_value
                    else:
                        await asyncio.sleep(min(backoff * (2**attempt), max_delay))

            return fallback_return_value

        return wrapper

    return decorator


class AsyncLRUCache(Generic[T]):
    def __init__(self, maxsize: int = 128):
        self.maxsize = maxsize
        self.cache: OrderedDict[str, T] = OrderedDict()
        self.lock = asyncio.Lock()

    async def get(self, key: str) -> T:
        async with self.lock:
            if key not in self.cache:
                raise KeyError(key)

            value = self.cache.pop(key)
            self.cache[key] = value
            return value

    async def put(self, key: str, value: T) -> None:
        async with self.lock:
            if key in self.cache:
                self.cache.pop(key)
            elif len(self.cache) >= self.maxsize:
                self.cache.popitem(last=False)
            self.cache[key] = value


def acache(
    maxsize: int = 2048,
) -> Callable[
    [Callable[P, Coroutine[None, None, T]]], Callable[P, Coroutine[None, None, T]]
]:
    def decorator(
        func: Callable[P, Coroutine[None, None, T]]
    ) -> Callable[P, Coroutine[None, None, T]]:
        cache = AsyncLRUCache[T](maxsize)

        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if settings.env == "TEST":
                return await func(*args, **kwargs)

            _args = [a for a in args if not isinstance(a, AsyncSession)]
            _kwargs = {
                k: v for k, v in kwargs.items() if not isinstance(v, AsyncSession)
            }

            key = str((_args, frozenset(_kwargs.items())))

            try:
                return await cache.get(key)
            except KeyError:
                value = await func(*args, **kwargs)
                await cache.put(key, value)
                return value

        return wrapper

    return decorator
