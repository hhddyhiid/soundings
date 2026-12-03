"""The small set of failures the pipeline is allowed to reason about."""

from __future__ import annotations

from .http import describe_status


class SoundingsError(Exception):
    """Base class so callers can catch everything this package raises."""


class ProviderError(SoundingsError):
    """A source answered, but not with data we can use."""

    def __init__(self, source: str, status: int, detail: str = "") -> None:
        self.source = source
        self.status = status
        self.detail = detail
        super().__init__(f"{source}: {describe_status(status)} {detail}".strip())


class RateLimited(ProviderError):
    """The source throttled us.  Never retried more than once: hammering a
    shared public endpoint is the opposite of polite and never helps."""

    def __init__(self, source: str, status: int = 429, detail: str = "") -> None:
        super().__init__(source, status, detail)


class Unauthorised(ProviderError):
    """The endpoint needs a key we do not have (Coingecko onchain data)."""

    def __init__(self, source: str, status: int = 401, detail: str = "") -> None:
        super().__init__(source, status, detail)


class NotFound(ProviderError):
    def __init__(self, source: str, status: int = 404, detail: str = "") -> None:
        super().__init__(source, status, detail)


class NoQuote(SoundingsError):
    """The router had no route at this size (or returned an unusable quote)."""

    def __init__(self, mint: str, size_usd: float, detail: str = "") -> None:
        self.mint = mint
        self.size_usd = size_usd
        super().__init__(f"no quote for {mint} at ${size_usd:,.0f} {detail}".strip())
