import hashlib
import re
from copy import deepcopy
from typing import Any, Generator, Sequence, TypeVar, Union
from urllib.parse import urlparse

from bs4 import BeautifulSoup

K = TypeVar("K", bound=str)
T = TypeVar("T")

TValue1 = TypeVar("TValue1")
TValue2 = TypeVar("TValue2")


def dig(d: dict[Any, Any], *args: str) -> Any:
    new = deepcopy(d)
    for arg in args:
        new = new.get(arg)  # type: ignore

        if new is None:
            return None

    return new


def strip_scheme(url: str) -> str:
    parsed = urlparse(url)
    scheme = "%s://" % parsed.scheme
    return parsed.geturl().replace(scheme, "", 1)


def extract_text_from_html(html: str | None) -> str | None:
    if not html:
        return None

    soup = BeautifulSoup(html, features="html.parser")

    for script in soup(["script", "style"]):
        script.extract()

    text = soup.get_text(" ")

    lines = (line.strip() for line in text.splitlines())

    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))

    return "\n".join(chunk for chunk in chunks if chunk)


def chunk(xs: Sequence[T], chunk_size: int) -> Generator[Sequence[T], None, None]:
    for i in range(0, len(xs), chunk_size):
        yield xs[i : i + chunk_size]


def update_dict(
    old: dict[K, TValue1], new: dict[K, TValue2]
) -> dict[K, Union[TValue1, TValue2]]:
    _old: dict[K, TValue1] = deepcopy(old) or {}
    _new: dict[K, TValue2] = deepcopy(new) or {}

    return {**_old, **_new}


def create_md5_hash(string: str) -> str:
    return hashlib.md5(string.encode()).hexdigest()


def remove_non_alphas(s: str | None) -> str | None:
    if s:
        return re.sub(r"[^a-zA-Z0-9/#\. ]+", "", s)

    return None
