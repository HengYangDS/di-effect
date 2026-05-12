# Proposal: Fix Pre-Push Strict Audit

---

## Why

The local branch publication gate blocked `dev` and `master` synchronization because the strict
quality audit found type annotation gaps in the MCP smoke command surface added during the
2026-05-12 hosted CI bootstrap hardening work. The failure happened before any remote update, so
remote CI could not start.

This change makes the pre-push strict audit reproducible and clean locally before retrying remote
publication.

---

## What Changes

In scope:

- Replace explicit `Any` and missing test fixture annotations in the MCP smoke command/test surface.
- Keep subprocess capture style aligned with the strict Ruff profile.
- Regenerate quality tooling inventory after the new command surface became directly referenced.

Out of scope:

- Changing branch publication policy.
- Changing remote CI topology or protected branch rules.
- Changing MCP smoke runtime behavior beyond type-surface hardening.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-strict-quality-audit; reuse=extend; change=branch
  publication proof lanes must fail before remote mutation when strict quality audit surfaces are
  not clean and must expose local remediation evidence; facet:lifecycle=validation;
  facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `di-effect workspace mcp smoke`
  - `di-effect repo check quality strict-audits`
  - `docs/_generated/quality_tooling_inventory.md`
  - `tests/_cli_output.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke_command.py`

- Interfaces, migrations, or operational risks:

  - Local pre-push remains the first blocking surface for strict audit failures.
  - Remote publication is retried only after local strict-audit and changed-test evidence passes.
