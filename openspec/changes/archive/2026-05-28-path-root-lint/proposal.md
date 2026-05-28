# Proposal: Path Current Directory Lint

---

## Why

Full pre-push policy blocked publication because the strict Ruff audit reported `PTH201` for
`DEFAULT_ROOT = Path('.')` in the Markdown reference-label validator. The branch publication proof
lane worked correctly: it stopped before remote mutation and surfaced the exact code row that needed
repair.

The repair is mechanical and local to the owner module: use `Path()` for the current-directory
default without changing reference-label scan behavior.

---

## What Changes

In scope:

- Replace `Path('.')` with `Path()` in the reference-label validation runtime.
- Keep default Markdown selection behavior unchanged.
- Add OpenSpec evidence that strict publication-blocking audit findings are repaired before retry.

Out of scope:

- Changing reference-label semantics.
- Changing strict audit configuration or Ruff policy.
- Adding a new compatibility shim or lint exception.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-strict-quality; reuse=extend; change=strict audit retry
  evidence covers local code repair for Ruff diagnostics before branch publication retries

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/docs/content/markdown/reference_labels/validation.py
    ```

  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - No public command or data format changes.
  - The pre-push proof lane remains unchanged; this only removes the reported strict Ruff finding.
