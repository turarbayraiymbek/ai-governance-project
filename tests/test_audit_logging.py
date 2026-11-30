from datetime import datetime

from app.assistant import MockModel, SupportAssistant
from app.audit_logger import AuditLogger, EventType


def make_bot(tmp_path):
    logger = AuditLogger(tmp_path / "audit.log")
    return SupportAssistant(model=MockModel(), logger=logger), logger


def types(logger):
    return [e["event_type"] for e in logger.read_events()]


def test_normal_request_events(tmp_path):
    bot, logger = make_bot(tmp_path)
    bot.handle("How long does delivery take?")
    assert types(logger) == [EventType.REQUEST_RECEIVED, EventType.AI_RESPONSE_GENERATED]


def test_pii_events(tmp_path):
    bot, logger = make_bot(tmp_path)
    bot.handle("My order, contact john@example.com")
    t = types(logger)
    assert EventType.PII_MASKED in t
    assert EventType.GOVERNANCE_CONTROL_TRIGGERED in t


def test_human_review_events(tmp_path):
    bot, logger = make_bot(tmp_path)
    bot.handle("Should this customer receive a loan?")
    t = types(logger)
    assert EventType.HUMAN_REVIEW_REQUESTED in t
    assert EventType.GOVERNANCE_CONTROL_TRIGGERED in t
    assert EventType.AI_RESPONSE_GENERATED not in t


def test_events_have_timestamp_and_type(tmp_path):
    bot, logger = make_bot(tmp_path)
    bot.handle("Where is my order?")
    for event in logger.read_events():
        datetime.fromisoformat(event["timestamp"])  # valid ISO timestamp
        assert event["event_type"]
        assert event["request_id"]


def test_no_pii_or_secrets_in_log(tmp_path):
    bot, logger = make_bot(tmp_path)
    bot.handle("Loan please. john@example.com +77011234567 password=qwerty123")
    logger.log_event("TEST", "x", api_key="sk-abcdefghijklmnop", note="token: abc123")
    content = (tmp_path / "audit.log").read_text(encoding="utf-8")
    for secret in ["john@example.com", "77011234567", "qwerty123",
                   "sk-abcdefghijklmnop", "abc123"]:
        assert secret not in content
