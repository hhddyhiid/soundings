"""Providers: the only code that knows what a URL looks like."""

from .base import Fetched, ensure_ok
from .fixtures import Fixtures, FixtureMissing

__all__ = ["Fetched", "ensure_ok", "Fixtures", "FixtureMissing"]
