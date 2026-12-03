"""Replay recorded responses, so the demo works with no network and no key.

Each file under ``fixtures/recorded`` wraps a verbatim response body with the
request that produced it.  Replaying is byte-for-byte: the status (200, 401,
429, 404) and the timestamp travel with the body, so an offline run exercises
exactly the same parsing and degradation paths as a live one.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..errors import SoundingsError
from ..http import Response


class FixtureMissing(SoundingsError):
    def __init__(self, key: str, directory: Path) -> None:
        self.key = key
        super().__init__(f"no recorded fixture {key!r} in {directory}")


class Fixtures:
    def __init__(self, directory: Path | str) -> None:
        self.directory = Path(directory)
        self._cache: dict[str, dict] = {}

    def _load(self, key: str) -> dict:
        if key in self._cache:
            return self._cache[key]
        path = self.directory / f"{key}.json"
        if not path.exists():
            raise FixtureMissing(key, self.directory)
        with path.open(encoding="utf-8") as handle:
            wrapped = json.load(handle)
        if "meta" not in wrapped or "body" not in wrapped:
            raise SoundingsError(f"fixture {path} is not a wrapped response")
        self._cache[key] = wrapped
        return wrapped

    def has(self, key: str) -> bool:
        return (self.directory / f"{key}.json").exists()

    def keys(self) -> list[str]:
        return sorted(p.stem for p in self.directory.glob("*.json"))

    def response(self, key: str) -> Response:
        wrapped = self._load(key)
        meta = wrapped["meta"]
        return Response(
            payload=wrapped["body"],
            status=int(meta.get("status", 200)),
            url=meta.get("url", f"fixture://{key}"),
            source=meta.get("source") or _source_from_key(key),
            fetched_at=meta.get("fetched_at", "1970-01-01T00:00:00Z"),
            note=meta.get("note", ""),
        )


def _source_from_key(key: str) -> str:
    if key.startswith("cg."):
        return "coingecko"
    if key.startswith("gt."):
        return "geckoterminal"
    if key.startswith("jup."):
        return "jupiter"
    if key.startswith("rpc."):
        return "solana-rpc"
    return "unknown"
