"""An evidence ledger: every figure in the report has to point at a request.

This is the cheapest way to keep an analysis honest.  Nothing in the rendered
report is allowed to be a literal typed into a template; the renderer asks the
ledger for a value, the ledger returns the value *and* the reference of the
request that produced it, and a test walks the finished report to check that
each reference exists and each source is attributed.

A source that refused (401 without a key, 429 while throttled) is recorded as
evidence too.  "We could not read this" is a finding, not something to paper
over with an estimate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True)
class Evidence:
    key: str
    label: str
    value: float | str | None
    unit: str
    source: str
    endpoint: str
    #: ``None`` for a derived row — a figure this run computed, which no request
    #: answered.  v6.10 (N2): the JSON says ``"derived"`` for it; printing an
    #: integer there credited a call that never happened.
    status: int | None
    fetched_at: str
    note: str = ""

    @property
    def derived(self) -> bool:
        """True when the figure was computed from other rows, not read."""
        return self.status is None

    @property
    def ok(self) -> bool:
        return self.value is not None and (self.status is None or self.status == 200)

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
            "endpoint": self.endpoint,
            "status": "derived" if self.status is None else self.status,
            "fetched_at": self.fetched_at,
            "note": self.note,
        }


class DuplicateEvidence(KeyError):
    pass


#: v6.9 (U6): evidence rows a run **computes** rather than reads.  The depth at a
#: target is interpolated between two quotes that were returned; no request ever
#: answered `$4,400`, so its status is `derived`, not `200 ok` — a successful
#: measurement of a size nobody quoted.
DERIVED_PREFIXES: tuple[str, ...] = ("depth.",)


def is_derived(key: str) -> bool:
    """Whether this evidence row is computed from other rows, not read."""
    return str(key).startswith(DERIVED_PREFIXES)


@dataclass
class Ledger:
    """Insertion-ordered evidence store with stable citation references."""

    entries: dict[str, Evidence] = field(default_factory=dict)

    def add(self, *, key: str, label: str, value: float | str | None, unit: str,
            source: str, endpoint: str, status: int | None = 200, fetched_at: str,
            note: str = "", replace: bool = False) -> Evidence:
        if key in self.entries and not replace:
            existing = self.entries[key]
            if existing.value != value or existing.status != status:
                raise DuplicateEvidence(
                    f"evidence {key!r} already recorded as {existing.value!r} "
                    f"(HTTP {existing.status}); refusing to overwrite with {value!r}"
                )
            return existing
        item = Evidence(key=key, label=label, value=value, unit=unit, source=source,
                        endpoint=endpoint, status=status, fetched_at=fetched_at, note=note)
        self.entries[key] = item
        return item

    def __contains__(self, key: str) -> bool:
        return key in self.entries

    def __len__(self) -> int:
        return len(self.entries)

    def ref(self, key: str) -> str:
        """Citation marker such as ``[E12]`` (1-based, insertion order)."""
        keys = list(self.entries)
        try:
            return f"[E{keys.index(key) + 1}]"
        except ValueError as exc:
            raise KeyError(f"no evidence recorded for {key!r}") from exc

    def value(self, key: str) -> float | str | None:
        return self.entries[key].value

    def number(self, key: str) -> float:
        value = self.entries[key].value
        if value is None:
            raise KeyError(f"evidence {key!r} has no value")
        return float(value)

    def status(self, key: str) -> int | None:
        return self.entries[key].status

    def labelled(self, key: str, fmt: str = "{value:,.0f}") -> str:
        """``$1,234 [E3]`` — the only way a number reaches a rendered report."""
        item = self.entries[key]
        if item.value is None:
            return f"n/a {self.ref(key)}"
        if isinstance(item.value, str):
            return f"{item.value} {self.ref(key)}"
        return f"{fmt.format(value=item.value)} {self.ref(key)}"

    def by_source(self) -> dict[str, list[Evidence]]:
        out: dict[str, list[Evidence]] = {}
        for item in self.entries.values():
            out.setdefault(item.source, []).append(item)
        return out

    def failures(self) -> list[Evidence]:
        #: A derived row is not a failure: it has no request to fail.
        return [e for e in self.entries.values()
                if not e.derived and (e.status != 200 or e.value is None)]

    def source_summary(self) -> list[dict[str, Any]]:
        summary = []
        for source, items in self.by_source().items():
            summary.append({
                "source": source,
                "requests": len(items),
                "ok": sum(1 for e in items if e.ok),
                "refused": [{"status": e.status, "endpoint": e.endpoint} for e in items if not e.ok],
                "fetched_at": items[0].fetched_at if items else None,
            })
        return summary

    def cite_many(self, keys: Iterable[str]) -> str:
        refs = []
        for key in keys:
            if key in self.entries:
                refs.append(self.ref(key))
        return " ".join(refs)
