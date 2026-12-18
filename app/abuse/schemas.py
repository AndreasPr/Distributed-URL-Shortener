"""Validate classification output and human moderation input.

The provider supplies a constrained judgment. Application code produces
the assessment used for storage. Reviewer authorization belongs to the
request layer.
"""

from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

Verdict = Literal["clean", "suspicious", "malicious"]
Reason = Literal[
    "public_report",
    "homoglyph",
    "random_label",
    "base64_query",
    "ip_literal",
    "punycode",
    "mixed_script",
    "deep_subdomains",
    "suspicious_tld",
    "long_url",
    "many_digits",
    "many_specials",
    "brand_subdomain",
    "shortener_chain",
    "credential_path",
    "llm_uncertain",
    "llm_invalid_output",
    "llm_unavailable",
]


# A provider fills verdict, confidence and reasons. The classifier validates
# this reply and sets the assessment score, source and model in application
# code. Keep documentation outside this class because Pydantic sends its
# schema, including any class description, as part of the provider request.
class ModelVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    verdict: Verdict
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    reasons: list[Reason] = Field(min_length=1, max_length=8)


class Assessment(BaseModel):
    """Carry the decision selected by the classifier for one destination.

    Extra fields are rejected. The score depends on the classification mode
    and cannot be interpreted as a calibrated likelihood of harm.

    Attributes:
        verdict: Clean, suspicious or malicious classification before review.
        score: Finite risk indicator between zero and one.
        reasons: Recognized signals or reasons for falling back to review.
        source: Heuristic, model or combined decision path.
        model: Optional model identifier when a usable reply was received.
    """

    model_config = ConfigDict(extra="forbid")
    verdict: Verdict
    score: float = Field(ge=0, le=1, allow_inf_nan=False)
    reasons: list[Reason]
    source: Literal["heuristic", "llm", "combined"]
    model: str | None = None


class ReviewRequest(BaseModel):
    """Choose whether to allow or block a flagged link."""

    model_config = ConfigDict(extra="forbid")
    decision: Literal["allow", "block"]
