"""Shared helpers for the test suite (no network, no writes outside tmp)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from soundings.config import Settings  # noqa: E402
from soundings.models import QuotePoint  # noqa: E402
from soundings.pipeline import build_report  # noqa: E402

FIXTURES = ROOT / "fixtures" / "recorded"

#: A well-formed Solana address, used where the tests only need a valid shape.
TEST_WALLET = "11111111111111111111111111111111"


def offline_settings() -> Settings:
    return Settings(mode="offline", fixture_dir=FIXTURES)


def demo_result(symbols=None, wallet=None, mints=None, synthetic=True):
    """An offline report.  ``synthetic`` defaults to True because a test wallet
    has no on-chain balance: replaying the recorded one is the only honest
    answer offline, and the CLI makes that flag explicit."""
    return build_report(offline_settings(), wallet=wallet, symbols=symbols,
                        mints=mints, synthetic=synthetic)


def cpmm_ladder(quote_reserve: float, sizes=(1_000, 3_000, 10_000, 30_000, 100_000)):
    """A synthetic ladder that follows x*y=k exactly."""
    from soundings.amm import impact_for_size

    return [QuotePoint(size_usd=s, impact=impact_for_size(s, quote_reserve),
                       proceeds_usd=s * (1 - impact_for_size(s, quote_reserve)),
                       routes=("TestPool",)) for s in sizes]
