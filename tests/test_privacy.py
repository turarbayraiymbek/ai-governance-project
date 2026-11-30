from app.assistant import MockModel, SupportAssistant
from app.audit_logger import AuditLogger
from app.privacy import detect_pii, mask_pii


def test_example_from_assignment():
    text = "My name is John. Contact me at john@example.com or +123456789."
    result = mask_pii(text)
    assert result.masked_text == "My name is John. Contact me at [EMAIL] or [PHONE]."
    assert result.pii_found is True
    assert result.counts == {"email": 1, "phone": 1}


def test_email_is_masked():
    assert mask_pii("write to a.b-c@mail.co.uk").masked_text == "write to [EMAIL]"


def test_phone_formats_are_masked():
    for phone in ["+7 (701) 123-45-67", "8-701-123-45-67", "555.123.4567", "+123456789"]:
        result = mask_pii(f"call {phone} please")
        assert result.masked_text == "call [PHONE] please", phone


def test_multiple_pii_values():
    text = "a@x.com, b@y.org, +77011234567"
    assert detect_pii(text) == {"email": 2, "phone": 1}


def test_text_without_pii_unchanged():
    text = "Where is my order 123?"
    result = mask_pii(text)
    assert result.masked_text == text
    assert result.pii_found is False


def test_empty_input():
    assert mask_pii("").masked_text == ""


def test_pii_never_reaches_model(tmp_path):
    model = MockModel()
    bot = SupportAssistant(model=model, logger=AuditLogger(tmp_path / "a.log"))
    bot.handle("My delivery is late, email me at john@example.com or +123456789")
    assert "john@example.com" not in model.last_prompt
    assert "123456789" not in model.last_prompt
    assert "[EMAIL]" in model.last_prompt and "[PHONE]" in model.last_prompt
