"""PII detection and masking.

User input is passed through mask_pii() BEFORE it is sent to the AI model,
so the model (and any third-party API) never sees raw emails or phone numbers.
"""
import re
from dataclasses import dataclass, field

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Phone: optional "+", then at least 7 digits that may be separated by
# spaces, dashes, dots or brackets. Examples: +123456789, +7 (701) 123-45-67,
# 8-701-123-45-67, 555.123.4567
PHONE_PATTERN = re.compile(r"(?<![\w@])\+?\d(?:[\s\-.()]*\d){6,14}(?!\w)")

EMAIL_TOKEN = "[EMAIL]"
PHONE_TOKEN = "[PHONE]"


@dataclass
class MaskingResult:
    masked_text: str
    pii_found: bool
    # Only the TYPES and COUNTS of PII are kept, never the values themselves.
    counts: dict = field(default_factory=dict)


def detect_pii(text: str) -> dict:
    """Return how many emails and phone numbers are present in the text."""
    emails = EMAIL_PATTERN.findall(text)
    # Remove emails first so digits inside them are not treated as phones
    without_emails = EMAIL_PATTERN.sub(" ", text)
    phones = PHONE_PATTERN.findall(without_emails)
    return {"email": len(emails), "phone": len(phones)}


def mask_pii(text: str) -> MaskingResult:
    """Replace emails with [EMAIL] and phone numbers with [PHONE]."""
    if not text:
        return MaskingResult(masked_text=text or "", pii_found=False,
                             counts={"email": 0, "phone": 0})

    counts = detect_pii(text)
    masked = EMAIL_PATTERN.sub(EMAIL_TOKEN, text)   # emails first
    masked = PHONE_PATTERN.sub(PHONE_TOKEN, masked)
    return MaskingResult(
        masked_text=masked,
        pii_found=any(counts.values()),
        counts=counts,
    )
