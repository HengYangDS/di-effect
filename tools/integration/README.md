# Integration Tooling

Purpose: shared dependency stack for integration tests and cross-service local validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.integration.yml`](docker-compose.integration.yml)
- Bootstrap commands: `di-effect tools dolphindb bootstrap-admin`,
  `di-effect tools integration mysql bootstrap`

---

## Start

```bash
di-effect tools stacks up integration
```

---

## Stop

```bash
di-effect tools stacks down integration
```

---

## State

- `var/tools/integration/`

---

## Notes

- This stack is the shared substrate for integration scenarios, not a default-path repository
  runtime.
