# Proposal: strict-ruff-py36-alignment

---

## Why

Strict quality audits report two different classes of Python modernization debt: py36-safe `UP032`
string-format replacements and `UP021`/`UP022` subprocess rewrites that would require Python 3.7+
APIs. The repository contract still preserves py36+ runtime compatibility, so the strict Ruff lane
must distinguish safe modernization from incompatible rule suggestions.

---

## What Changes

In scope:

- Convert strict-audit `UP032` findings to py36-safe f-strings.
- Align the strict Ruff profile so it does not require `subprocess.run(text=...)` or
  `subprocess.run(capture_output=...)` while py36+ support remains active.
- Validate strict Ruff, py36 compatibility, and focused tests for the touched packages.

Out of scope:

- Dropping py36+ LTS support.
- Relaxing the normal Ruff or py36 compatibility gates.
- Repairing Markdown or Vale strict-audit debt in this change.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=strict-ruff-py36-compatibility; reuse=extend; change=Strict Ruff
  modernization must allow py36-safe rewrites while excluding py37+ subprocess rewrites from the
  enforced profile; facet:surface=schema; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/lint/python/ruff-strict.toml`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/`
  - `tests/unit/di_effect_governance/`
  - `tests/unit/di_effect_tooling/`

- Interfaces, migrations, or operational risks:

  - Strict Ruff remains stricter than normal Ruff, but its subprocess modernization rules stay
    subordinate to the py36 compatibility policy until the LTS epoch changes.
