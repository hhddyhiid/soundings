"""HTTP that is polite and boring: one retry, a timeout, no surprises.

A network failure is data.  This module never raises for a bad status; it
returns a :class:`Response` carrying the status so the pipeline can record
"401, needs a key" as evidence instead of crashing.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


#: Transport and fixture statuses that are not HTTP codes, plus the HTTP codes
#: a reader needs translated.  The ledger keeps the integer (it stays machine
#: readable and testable); the report prints the phrase.
STATUS_TEXT: dict[int, str] = {
    0: "no data",
    -1: "network error",
    -2: "not recorded",
    200: "ok",
    401: "needs API key",
    403: "forbidden",
    404: "not found",
    429: "rate limited",
}


def describe_status(status: int) -> str:
    """A short phrase for a status: ``-1`` is not ``HTTP -1`` to a reader."""
    if status in STATUS_TEXT:
        phrase = STATUS_TEXT[status]
        return phrase if status <= 0 else f"{status} {phrase}"
    if 200 <= status < 300:
        return f"{status} ok"
    return f"HTTP {status}"


@dataclass
class Response:
    payload: Any
    status: int
    url: str
    source: str
    fetched_at: str
    note: str = ""
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.status == 200 and self.payload is not None

    def describe(self) -> str:
        if self.ok:
            return f"{self.source} 200"
        if self.error:
            return f"{self.source} {describe_status(self.status)} ({self.error})"
        return f"{self.source} {describe_status(self.status)}"


class Transport:
    """Small JSON client.  Retries transient trouble once, and keeps its pace.

    ``min_interval`` is the polite floor between two requests to the same
    source.  The public indexers allow roughly 30 requests a minute; a live run
    that fired a dozen calls back-to-back was being throttled (429) for a
    reason it could avoid.  Offline runs pass 0 and never sleep.
    """

    def __init__(self, timeout: float = 25.0, retries: int = 1, sleep=time.sleep,
                 min_interval: float = 0.0, monotonic=time.monotonic) -> None:
        self.timeout = timeout
        self.retries = retries
        self._sleep = sleep
        self.min_interval = max(0.0, min_interval)
        self._monotonic = monotonic
        self._last_call: float | None = None

    @staticmethod
    def _retry_wait(exc: urllib.error.HTTPError, attempt: int) -> float:
        """Honour ``Retry-After`` when the server sends one; never sleep long.

        GeckoTerminal answers 429 with a hint; ignoring it and retrying after
        1.5 s is how a polite client becomes a nuisance.  The cap keeps a
        single unhelpful header from stalling a whole run.
        """
        header = ""
        try:
            header = (exc.headers or {}).get("Retry-After", "")  # type: ignore[assignment]
        except Exception:
            header = ""
        try:
            return min(8.0, max(0.5, float(str(header).strip())))
        except (TypeError, ValueError):
            return 1.5 * attempt

    def _pace(self) -> None:
        if self.min_interval <= 0:
            return
        now = self._monotonic()
        if self._last_call is not None:
            wait = self._last_call + self.min_interval - now
            if wait > 0:
                self._sleep(wait)
                now = self._monotonic()
        self._last_call = now

    def get_json(self, url: str, source: str, headers: dict[str, str] | None = None,
                 note: str = "") -> Response:
        return self._request(url, source, headers, note, body=None)

    def post_json(self, url: str, source: str, body: dict, headers: dict[str, str] | None = None,
                  note: str = "") -> Response:
        return self._request(url, source, headers, note, body=body)

    def _request(self, url: str, source: str, headers: dict[str, str] | None,
                 note: str, body: dict | None) -> Response:
        request_headers = {"accept": "application/json"}
        if headers:
            request_headers.update(headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            request_headers["content-type"] = "application/json"
        attempt = 0
        last_error = ""
        while True:
            self._pace()
            req = urllib.request.Request(url, data=data, headers=request_headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = resp.read().decode("utf-8", "replace")
                    try:
                        payload = json.loads(body)
                    except json.JSONDecodeError:
                        return Response(None, resp.status, url, source, utc_now(), note,
                                        error="response was not JSON")
                    return Response(payload, resp.status, url, source, utc_now(), note)
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", "replace")
                except Exception:
                    pass
                transient = exc.code in (429, 500, 502, 503, 504)
                if transient and attempt < self.retries:
                    attempt += 1
                    self._sleep(self._retry_wait(exc, attempt))
                    continue
                return Response(None, exc.code, url, source, utc_now(), note,
                                error=_short(body) or f"HTTP {exc.code}")
            except Exception as exc:  # timeout, DNS, reset
                last_error = repr(exc)[:160]
                if attempt < self.retries:
                    attempt += 1
                    self._sleep(1.5 * attempt)
                    continue
                return Response(None, -1, url, source, utc_now(), note, error=last_error)


def _short(body: str) -> str:
    body = " ".join(body.split())
    return body[:120]
