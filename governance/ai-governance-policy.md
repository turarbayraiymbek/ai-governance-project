# AI Governance Policy — AI Customer Support Assistant

Version 1.0 · Owner: AI Governance Committee · Based on NIST AI RMF, ISO/IEC 42001 and responsible AI practices

## 1. Purpose and Scope

The AI Customer Support Assistant answers routine customer questions about orders, delivery, returns, accounts and products. Its purpose is to reduce response time for simple requests.

**In scope:** informational answers to customer support questions.

**Out of scope (not allowed for the AI alone):** financial decisions (loans, credit limits, refunds, compensation), legal advice, medical advice, employment decisions, and closing or blocking customer accounts.

This policy covers the application code (`app/`), its logs, the review queue and the CI pipeline.

## 2. Data Protection

- Every user message passes through `app/privacy.py` **before** it is sent to the AI model.
- Email addresses are replaced with `[EMAIL]` and phone numbers with `[PHONE]`.
- The AI model, including any external API, receives only the masked text.
- The human review queue stores only the masked text.
- Audit logs store only the **type and number** of PII found, never the values.
- API keys are read from environment variables or GitHub Secrets and are never committed to the repository.
- The data minimisation principle applies: only data needed to answer the request is processed.

## 3. Human Oversight

`app/human_review.py` checks every request against defined trigger rules:

| Category | Example triggers |
|---|---|
| Financial decision | loan, credit limit, mortgage, refund, compensation, investment |
| Legal | lawsuit, sue, legal action |
| Medical | diagnosis, medication, prescription |
| Employment | hire, dismissal |
| Account action | close / delete / block my account |
| Escalation | "speak to a human", escalate |

When a trigger matches:

1. The AI model is **not called**, so no AI decision is generated.
2. A review ticket (`REV-XXXXXXXX`) is created with status `PENDING_REVIEW`.
3. The user receives the message: *"This request requires human review."*
4. An authorised employee resolves the ticket as `APPROVED` or `REJECTED`.

Any customer may also ask for a human agent at any time.

## 4. Transparency

- Every AI answer ends with the label: *"[AI-generated response. It may contain mistakes. Ask for a human agent at any time.]"*
- Users are told when their request was forwarded to a human reviewer.
- This policy and the risk register (`governance/risk-register.csv`) are kept in the repository and are available for review.

## 5. Audit Logging

`app/audit_logger.py` writes events in JSON Lines format to `logs/audit.log`. Each event contains a UTC timestamp, the event type, a request ID and sanitized details.

| Event type | When it is recorded |
|---|---|
| `USER_REQUEST_RECEIVED` | A message is received (only its length is stored) |
| `PII_DETECTED_AND_MASKED` | Email or phone numbers were masked (counts only) |
| `HUMAN_REVIEW_REQUESTED` | A request was sent to the review queue |
| `AI_RESPONSE_GENERATED` | The model produced an answer (model name and length) |
| `GOVERNANCE_CONTROL_TRIGGERED` | The PII protection or human oversight control fired |

The logger automatically redacts passwords, API keys, tokens and PII. Logs are excluded from git and are accessible only to the security team.

## 6. Incident Reporting

A governance or security incident includes any of the following: PII found in logs or sent to the model, a sensitive decision made by the AI without review, a successful prompt injection, a leaked API key, or a harmful or discriminatory answer.

The procedure is:

1. **Report** within 24 hours to the Information Security Officer (security@company.example) or open a GitHub issue with the `governance-incident` label. Do not include personal data in the issue.
2. **Contain:** disable the affected feature or rotate leaked keys.
3. **Investigate** using the audit log and its request IDs.
4. **Fix and verify:** add a regression test, then confirm that the `governance-checks` pipeline passes.
5. **Review:** update the risk register and this policy if needed.

## 7. Automated Verification

The GitHub Actions workflow `.github/workflows/governance-checks.yml` runs on every push and pull request. It checks that this policy and the risk register exist and runs the unit tests for all three controls. The pipeline fails if any check fails.
