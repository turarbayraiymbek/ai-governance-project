"""Audit logging of AI-related events.

Events are written as JSON Lines (one JSON object per line) with a UTC
timestamp and an event type. Secrets (passwords, API keys, tokens) and raw
PII are never written: details are sanitized before they reach the file.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from app.privacy import mask_pii


class EventType:
    REQUEST_RECEIVED = "USER_REQUEST_RECEIVED"
    PII_MASKED = "PII_DETECTED_AND_MASKED"
    HUMAN_REVIEW_REQUESTED = "HUMAN_REVIEW_REQUESTED"
    AI_RESPONSE_GENERATED = "AI_RESPONSE_GENERATED"
    GOVERNANCE_CONTROL_TRIGGERED = "GOVERNANCE_CONTROL_TRIGGERED"


# Keys whose values must never be stored
SENSITIVE_KEYS = {"password", "passwd", "api_key", "apikey", "token",
                  "access_token", "secret", "authorization", "raw_message"}

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{10,}"),                 # OpenAI-style keys
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]+"),          # bearer tokens
    re.compile(r"(?i)(password|api[_-]?key|token)\s*[:=]\s*\S+"),
]


def _sanitize(value):
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if k.lower() in SENSITIVE_KEYS else _sanitize(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize(v) for v in value]
    if isinstance(value, str):
        for pattern in SECRET_PATTERNS:
            value = pattern.sub("[REDACTED]", value)
        return mask_pii(value).masked_text
    return value


class AuditLogger:
    def __init__(self, log_path: str | Path = "logs/audit.log"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(self, event_type: str, request_id: str, **details) -> dict:
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "request_id": request_id,
            "details": _sanitize(details),
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def read_events(self) -> list:
        if not self.log_path.exists():
            return []
        with self.log_path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
