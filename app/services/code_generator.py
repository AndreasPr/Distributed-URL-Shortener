"""Supply short-code candidates to link creation.

Generators need no database session. The repository reserves codes and
decides how to handle collisions and reserved names.
"""

import secrets
from typing import Protocol

from app.utils.base62 import charset

CODE_LENGTH = 7


class CodeGenerator(Protocol):
    """Define the candidate source that repositories can substitute in tests."""

    def generate(self) -> str:
        """Return a URL-safe candidate, not a uniqueness guarantee."""
        ...


class RandomCodeGenerator:
    """Draw independent base-62 candidates without sharing mutable state."""

    def generate(self) -> str:
        """Return a fixed-length candidate sampled with replacement."""
        return "".join(secrets.choice(charset) for _ in range(CODE_LENGTH))
