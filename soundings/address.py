"""Base58 checks for Solana public keys.

A mint address and a wallet address are the same kind of thing on Solana: 32
bytes written in Bitcoin base58, 32-44 characters, no ``0``/``O``/``I``/``l``.
A string that does not decode to exactly 32 bytes cannot be an account, so
asking the network about it is a waste of a request and a misleading result.
"""

from __future__ import annotations

B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B58_INDEX = {char: index for index, char in enumerate(B58_ALPHABET)}

#: An account address is 32 bytes; base58 makes that 32-44 characters.
ADDRESS_BYTES = 32
MIN_LENGTH = 32
MAX_LENGTH = 44


def decode_base58(text: str) -> bytes | None:
    """Decode base58, or return ``None`` if the text is not base58 at all."""
    if not text:
        return None
    number = 0
    for char in text:
        index = B58_INDEX.get(char)
        if index is None:
            return None
        number = number * 58 + index
    body = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    leading = len(text) - len(text.lstrip("1"))
    return b"\x00" * leading + body


def is_address(text: str | None) -> bool:
    """True when ``text`` is a well-formed Solana account address."""
    if not isinstance(text, str):
        return False
    candidate = text.strip()
    if not (MIN_LENGTH <= len(candidate) <= MAX_LENGTH):
        return False
    raw = decode_base58(candidate)
    return raw is not None and len(raw) == ADDRESS_BYTES
