# Proposal: Terminal Style Audit Records

---

## Why

BP-034 says no large style rewrite should begin before the repository records pure core,
effect-program, provider-handler, generated projection, local mechanism deletion, and proof closure
candidates. That audit still exists only as prose, so future agents would have to rediscover the
same migration boundaries by broad search.

This change turns the terminal DI-Effect style audit into compact contract records. The records make
the next migration slices agent-friendly and keep implementation style convergence separate from
provider activation.

---

## What Changes

In scope:

- Add a shared implementation-style audit row contract and validation.
- Add terminal BP-034 audit rows for CLI, runners, services, policy, adapters, and data pipelines.
- Project those rows from the terminal architecture contract.
- Add focused tests for row validation and terminal coverage.

Out of scope:

- No broad source scanning.
- No large mechanical rewrite.
- No provider runtime activation.
- No new dependencies.
- No claim that audited surfaces have already migrated.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `ir-governance`: subject=terminal-style-audit-records; reuse=extend; change=make the BP-034
  DI-Effect implementation style audit machine-readable before style migration work begins

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/style/audits.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/style_audits.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_implementation_style_audits.py
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains a `style_audits` section.
  - The new rows are target migration facts only and do not execute or scan code.
