"""Encode integers with the shortener's case-sensitive alphabet.

The character order determines the result. This module supplies neither
randomness nor collision detection.
"""

charset = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def encode_base62(num: int) -> str:
    """Represent a positive identifier using lowercase letters first.

    Args:
        num: Integer identifier.

    Returns:
        Most significant digit first, or an empty string for zero or less.
    """
    base = len(charset)
    encoded = []

    while num > 0:
        remainder = num % base
        encoded.append(charset[remainder])
        num //= base

    return "".join(reversed(encoded))
