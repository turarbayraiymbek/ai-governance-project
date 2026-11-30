"""Demo for the lab defence: shows PII masking, human review and the audit log."""
import json
from pathlib import Path

from app.assistant import MockModel, SupportAssistant
from app.audit_logger import AuditLogger

log_file = Path("logs/demo_audit.log")
log_file.unlink(missing_ok=True)

model = MockModel()
bot = SupportAssistant(model=model, logger=AuditLogger(log_file))

messages = [
    "How long does delivery take?",
    "My name is John. Contact me at john@example.com or +123456789 about my order.",
    "Should this customer receive a loan?",
]

for msg in messages:
    model.last_prompt = None
    result = bot.handle(msg)
    print("=" * 70)
    print("USER:        ", msg)
    print("SENT TO AI:  ", model.last_prompt or "(model NOT called)")
    print("STATUS:      ", result["status"], result["ticket_id"] or "")
    print("RESPONSE:    ", result["response"])

print("=" * 70)
print("PENDING REVIEW QUEUE:", bot.review_queue.pending())
print("=" * 70)
print("AUDIT LOG (logs/demo_audit.log):")
for line in log_file.read_text(encoding="utf-8").splitlines():
    e = json.loads(line)
    print(f"{e['timestamp']}  {e['event_type']:<30} {e['details']}")
