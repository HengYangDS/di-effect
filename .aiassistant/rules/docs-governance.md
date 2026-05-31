---
apply: always
---

# Docs Governance

Use this rule for `docs/**` and `rules/**`.

This file is a thin adapter for JetBrains AI Assistant. Canonical repo instructions stay in
[`AGENTS.md`](../../AGENTS.md) and the linked docs/rules surfaces below.

---

## Canonical sources

- Read [`AGENTS.md`](../../AGENTS.md) first.
- Treat [`docs/README.md`](../../docs/README.md),
  [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md), and
  [`rules/README.md`](../../rules/README.md) as the authority order described there.
- Use [`docs/guides/reference/repo-layout.md`](../../docs/guides/reference/repo-layout.md) for path
  and artifact policy.

---

## Working expectations

- Keep SSOT concise and MECE. Do not duplicate facts across multiple docs when one canonical home
  already exists.
- Update reference maps, indexes, or cross-links when moving or adding normative docs.
- Distinguish tracked source docs from generated outputs. Generated artifacts belong under `var/`
  and must not become the new authority layer.
- When repo behavior, public APIs, or architecture contracts change, update the relevant SSOT or ADR
  before or alongside code changes.
