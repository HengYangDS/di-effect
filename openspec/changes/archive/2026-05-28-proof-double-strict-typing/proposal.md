# Proposal: Proof Double Strict Typing

---

## Why

The full pre-push proof lane runs strict quality profiles over changed proof assets. The
`rules-link-label-proof-cache` batch added focused test doubles for the Markdown reference-label
cache path, but those doubles used untyped `*args` and `**kwargs`. Fast changed-scope policy passed,
while full pre-push correctly rejected the proof asset under strict typing.

This is a proof-lane closure gap, not a new runtime capability.

---

## What Changes

In scope:

- Type the Markdown reference-label test doubles used by the cache proof.
- Keep callable recovery explicit through typed casts instead of weakening strict audit rules.
- Capture the proof-lane expectation that strict profiles apply to test doubles used as governance
  proof assets.

Out of scope:

- Changing Markdown reference-label runtime behavior.
- Adding a new typing exception or strict-audit bypass.
- Expanding the proof ledger or skill portfolio.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-proof-assets; reuse=extend; change=governance proof test
  doubles remain typed under full strict quality profiles

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`

- Interfaces, migrations, or operational risks:

  - No public command or runtime interface changes.
  - Strict audit remains blocking; this change removes the local proof-asset violation.
