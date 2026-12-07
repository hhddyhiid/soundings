"""Soundings — how deep is Solana's long tail, really?

The package answers one question with measurement instead of belief:

    For a token that trades on Solana, how many dollars could leave before the
    price falls 5%?

`TVL` is not that number: it counts both sides of a pool, it is reported by
indexers that may lag, and it says nothing about what a router can actually
execute against.  Soundings measures the answer by asking a live router for
quotes at increasing sizes, then publishes the gap between what the market
reports and what it will actually absorb.
"""

__version__ = "0.6.10"
__all__ = ["__version__"]
