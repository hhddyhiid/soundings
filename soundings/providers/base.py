"""Shared plumbing for the four data sources.

Providers do two jobs and no more: produce a request, and parse the answer into
the small dataclasses in :mod:`soundings.models`.  All arithmetic happens
elsewhere, which is what makes the arithmetic testable without a network.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..errors import NotFound, ProviderError, RateLimited, Unauthorised
from ..http import Response
from .fixtures import FixtureMissing

#: status used when a fixture was never recorded: distinct from a live refusal
NOT_RECORDED = -2


def fixture_response(fixtures, key: str) -> Response:
    """Replay a fixture, or answer 'not recorded' instead of raising.

    Offline mode must not explode because a run asked for something the
    recorder did not capture; it must say so on the number it could not fill.
    """
    try:
        return fixtures.response(key)
    except FixtureMissing:
        return Response(None, NOT_RECORDED, f"fixture://{key}", "fixture", "unknown",
                        error="response was not recorded")


@dataclass
class Fetched:
    data: Any
    source: str
    url: str
    status: int
    fetched_at: str
    note: str = ""
    error: str = ""

    @classmethod
    def from_response(cls, response: Response, data: Any = None) -> "Fetched":
        return cls(data=data, source=response.source, url=response.url,
                   status=response.status, fetched_at=response.fetched_at,
                   note=response.note, error=response.error)

    @property
    def ok(self) -> bool:
        return self.status == 200


def ensure_ok(fetched: Fetched) -> Fetched:
    """Raise the specific error a refusal deserves, or return the data."""
    if fetched.status == 200:
        return fetched
    if fetched.status == 429:
        raise RateLimited(fetched.source, 429, fetched.error)
    if fetched.status in (401, 403):
        raise Unauthorised(fetched.source, fetched.status, fetched.error)
    if fetched.status == 404:
        raise NotFound(fetched.source, 404, fetched.error)
    raise ProviderError(fetched.source, fetched.status, fetched.error)


def as_float(value: Any) -> float | None:
    """Indexer payloads are strings, sometimes null, occasionally ''."""
    if value is None or value == "":
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out and out not in (float("inf"), float("-inf")) else None


def as_int(value: Any) -> int | None:
    number = as_float(value)
    return None if number is None else int(number)
