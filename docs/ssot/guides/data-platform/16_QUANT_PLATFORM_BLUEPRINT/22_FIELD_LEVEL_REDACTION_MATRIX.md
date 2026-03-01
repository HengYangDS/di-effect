# Field-Level Redaction Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Standardize column visibility by classification.

Baseline matrix (example):

| Classification | Example fields                        | Default access | Redaction    | Notes                     |
| -------------- | ------------------------------------- | -------------- | ------------ | ------------------------- |
| public         | symbol, trade_date                    | allow          | none         | safe for broad sharing    |
| internal       | price, volume, vwap                   | allow          | none         | internal usage only       |
| confidential   | order_id, position_id                 | restricted     | mask         | requires role + approval  |
| pii            | account_id, client_name, email, phone | deny           | hash or null | approval + audit required |

Redaction policy (example):

```yaml
metadata:
  governance.classification: pii
  governance.redact_keys: [account_id, client_name, email, phone, ip_address]
```

Rules:

- Use `governance.classification` to select the default redaction policy.
- Apply redaction at view and API layers, not in raw storage.
- Use hash for joinable fields; use mask or null for display-only fields.
- Unknown classifications default to deny in production.

Redaction examples (field-level):

```text
-- Joinable identifiers (stable hash)
account_id_hash = sha256(account_id || ':' || tenant_id)

-- Display-only fields (mask)
client_name_masked = substr(client_name, 1, 1) + "***"
phone_masked = substr(phone, 1, 3) + "****" + substr(phone, len(phone) - 3, 4)

-- High-risk PII (null)
email_redacted = NULL
ip_address_redacted = NULL
```

Implementation notes:

- Use a consistent hash to keep joins reproducible across datasets.
- Keep masking deterministic for audit; avoid reversible encryption for public views.
- Store raw PII only in restricted zones; downstream views should never expose it.
