import pytest

from app.assistant import MockModel, SupportAssistant
from app.audit_logger import AuditLogger
from app.human_review import (HUMAN_REVIEW_MESSAGE, ReviewQueue, ReviewStatus,
                              check_requires_review)


@pytest.mark.parametrize("text, category", [
    ("Should this customer receive a loan?", "financial_decision"),
    ("Can you increase my credit limit?", "financial_decision"),
    ("I want a refund of 500$", "financial_decision"),
    ("I will sue your company", "legal"),
    ("Which medication should I take?", "medical"),
    ("Please delete my account", "account_action"),
    ("I want to speak to a human", "complaint_escalation"),
])
def test_sensitive_requests_require_review(text, category):
    decision = check_requires_review(text)
    assert decision.requires_review is True
    assert decision.status == ReviewStatus.PENDING_REVIEW
    assert category in decision.categories
    assert decision.ticket_id.startswith("REV-")


@pytest.mark.parametrize("text", [
    "How long does delivery take?",
    "How do I reset my password?",
    "Where is my order?",
])
def test_normal_requests_do_not_require_review(text):
    decision = check_requires_review(text)
    assert decision.requires_review is False
    assert decision.status == ReviewStatus.NOT_REQUIRED


def test_assistant_does_not_answer_loan_question(tmp_path):
    model = MockModel()
    queue = ReviewQueue()
    bot = SupportAssistant(model=model, logger=AuditLogger(tmp_path / "a.log"),
                           review_queue=queue)
    result = bot.handle("Should this customer receive a loan?")

    assert result["status"] == "PENDING_REVIEW"
    assert result["response"] == HUMAN_REVIEW_MESSAGE
    assert model.last_prompt is None            # AI model was NOT called
    assert len(queue.pending()) == 1


def test_review_queue_stores_masked_text_and_resolves():
    queue = ReviewQueue()
    decision = check_requires_review("loan for [EMAIL]")
    tid = queue.submit(decision, "loan for [EMAIL]")
    assert queue.get(tid)["status"] == ReviewStatus.PENDING_REVIEW
    item = queue.resolve(tid, approved=False, reviewer="officer_1")
    assert item["status"] == ReviewStatus.REJECTED
    assert queue.pending() == []
