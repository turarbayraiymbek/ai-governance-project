"""Human oversight: detect requests that must not be decided by the AI alone.

If a request matches a sensitive category (financial decisions, legal,
medical, employment, account closure, etc.) the assistant does NOT produce a
final answer. A review ticket with status PENDING_REVIEW is created instead.
"""
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

HUMAN_REVIEW_MESSAGE = "This request requires human review."


class ReviewStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


# Trigger conditions: category -> list of regex patterns (case-insensitive)
REVIEW_RULES = {
    "financial_decision": [
        r"\bloans?\b", r"\bcredit (limit|line|card|approval)\b", r"\bmortgage\b",
        r"\brefund\b", r"\bcompensation\b", r"\bwrite[- ]?off\b",
        r"\binvest(ment)?\b",
    ],
    "legal": [r"\blawsuit\b", r"\bsue\b", r"\blegal (action|advice)\b", r"\bcontract termination\b"],
    "medical": [r"\bdiagnos(is|e)\b", r"\bmedication\b", r"\bprescri(be|ption)\b"],
    "employment": [r"\bfire (him|her|them|this employee)\b", r"\bhire\b", r"\bdismiss(al)?\b"],
    "account_action": [r"\b(close|delete|block|suspend) (my|the|this|his|her) account\b"],
    "complaint_escalation": [r"\bspeak (to|with) a (human|manager|person)\b", r"\bescalat(e|ion)\b"],
}

_COMPILED = {cat: [re.compile(p, re.IGNORECASE) for p in pats]
             for cat, pats in REVIEW_RULES.items()}


@dataclass
class ReviewDecision:
    requires_review: bool
    status: ReviewStatus
    categories: list = field(default_factory=list)
    ticket_id: str | None = None


def check_requires_review(text: str) -> ReviewDecision:
    """Decide whether a request has to be handled by a human."""
    matched = [cat for cat, patterns in _COMPILED.items()
               if any(p.search(text or "") for p in patterns)]
    if matched:
        return ReviewDecision(True, ReviewStatus.PENDING_REVIEW, matched,
                              ticket_id=f"REV-{uuid.uuid4().hex[:8].upper()}")
    return ReviewDecision(False, ReviewStatus.NOT_REQUIRED)


class ReviewQueue:
    """Simulated human review workflow (no real dashboard needed)."""

    def __init__(self):
        self._items = {}

    def submit(self, decision: ReviewDecision, masked_request: str) -> str:
        # Only the MASKED request is stored in the queue.
        self._items[decision.ticket_id] = {
            "ticket_id": decision.ticket_id,
            "request": masked_request,
            "categories": decision.categories,
            "status": ReviewStatus.PENDING_REVIEW,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "reviewer": None,
        }
        return decision.ticket_id

    def get(self, ticket_id: str) -> dict:
        return self._items[ticket_id]

    def pending(self) -> list:
        return [i for i in self._items.values()
                if i["status"] == ReviewStatus.PENDING_REVIEW]

    def resolve(self, ticket_id: str, approved: bool, reviewer: str) -> dict:
        item = self._items[ticket_id]
        item["status"] = ReviewStatus.APPROVED if approved else ReviewStatus.REJECTED
        item["reviewer"] = reviewer
        return item
