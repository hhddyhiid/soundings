"""Runtime configuration, read from the environment exactly once."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
DEFAULT_FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "recorded"

CG_BASE = "https://api.coingecko.com/api/v3"
GT_BASE = "https://api.geckoterminal.com/api/v2"
JUP_BASE = "https://lite-api.jup.ag"
RPC_URL = "https://api.mainnet-beta.solana.com"

#: The sale sizes we ask the router about, in USD.  Geometric enough that a
#: log-log interpolation between neighbours is accurate to a few percent, and
#: wide enough to bracket a 5% impact for tokens from $1k to $3M deep.
DEFAULT_LADDER = (1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000)

#: Mints that are quote currency rather than "the long tail".  A pool whose
#: base token is one of these is a market, not a subject.
MAJORS = {
    "So11111111111111111111111111111111111111112": "SOL",
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC",
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": "USDT",
}


@dataclass(frozen=True)
class Settings:
    """Everything a run needs to know, resolved before any request is made."""

    mode: str = "offline"  # "offline" (fixtures) or "live" (network)
    cg_api_key: str | None = None
    fixture_dir: Path = field(default=DEFAULT_FIXTURE_DIR)
    cg_base: str = CG_BASE
    gt_base: str = GT_BASE
    jup_base: str = JUP_BASE
    rpc_url: str = RPC_URL
    timeout: float = 25.0
    retries: int = 1
    target_impact: float = 0.05
    ladder: tuple[int, ...] = DEFAULT_LADDER
    #: Scale applied to the per-source request spacing below.  0 disables the
    #: pause (tests, offline); 1.0 is polite enough for the public endpoints.
    pause_scale: float = 1.0
    base_path: str = ""  # e.g. "/soundings" when served behind a reverse proxy
    port: int = 8000
    out_dir: Path = PROJECT_ROOT / "demo_output"

    @property
    def live(self) -> bool:
        return self.mode == "live"

    def pause_for(self, source: str) -> float:
        """Seconds to leave between two live calls to the same source.

        GeckoTerminal and the public Coingecko tier allow ~30 requests/min, so
        two seconds is the polite floor; Jupiter's lite router is more generous
        and the public RPC throttles per method.  Offline mode never sleeps.
        """
        if not self.live or self.pause_scale <= 0:
            return 0.0
        base = {"coingecko": 2.6, "geckoterminal": 2.6,
                "jupiter": 0.35, "solana-rpc": 0.5}.get(source, 0.5)
        return base * self.pause_scale

    @classmethod
    def from_env(cls, mode: str | None = None, fixture_dir: str | Path | None = None) -> "Settings":
        resolved_mode = mode or os.environ.get("SOUNDINGS_MODE", "offline")
        if resolved_mode not in ("offline", "live"):
            raise ValueError(f"SOUNDINGS_MODE must be offline or live, got {resolved_mode!r}")
        key = os.environ.get("COINGECKO_API_KEY") or None
        rpc = os.environ.get("SOUNDINGS_RPC_URL") or RPC_URL
        timeout = float(os.environ.get("SOUNDINGS_TIMEOUT", "25"))
        pause = float(os.environ.get("SOUNDINGS_PAUSE_SCALE", "1"))
        base_path = _normalise_base_path(os.environ.get("SOUNDINGS_BASE_PATH", ""))
        port = int(os.environ.get("PORT") or os.environ.get("SOUNDINGS_PORT") or 8000)
        return cls(
            mode=resolved_mode,
            cg_api_key=key,
            fixture_dir=Path(fixture_dir) if fixture_dir else DEFAULT_FIXTURE_DIR,
            rpc_url=rpc,
            timeout=timeout,
            pause_scale=pause,
            base_path=base_path,
            port=port,
        )


def _normalise_base_path(value: str) -> str:
    """``/soundings/`` -> ``/soundings``; ``/`` -> ``""``.

    A deployment behind a path prefix (the reference deployment lives at
    ``/soundings/``) needs its form action and links to carry that prefix, or
    the mint box posts to the wrong path.
    """
    text = (value or "").strip()
    if not text or text == "/":
        return ""
    if not text.startswith("/"):
        text = "/" + text
    return text.rstrip("/")
