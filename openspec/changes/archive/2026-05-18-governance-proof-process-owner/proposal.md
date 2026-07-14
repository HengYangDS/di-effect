# Proposal: governance-proof-process-owner

---

## Why

The governance filesystem proof runner executes explicit proof commands and writes command-result
evidence, but its adapter module still owned the raw process primitive directly. That made the
process-lifecycle audit fail closed and kept two responsibilities in one file:

- proof selection and evidence payload writing
- local subprocess execution and timeout normalization

The package cannot import `di_effect_tooling.process.commands.execution` without reversing the
assembly dependency direction. The governance package therefore needs its own explicit process
lifecycle owner for filesystem proof commands, and the audit must recognize only that owner.

---

## What Changes

In scope:

- Move governance proof command subprocess execution behind a package-local filesystem process
  owner.
- Keep `CommandProofRunner` responsible for proof command selection, failure translation, and JSON
  evidence writing.
- Extend the process-lifecycle audit allowlist to the explicit governance process owner only.
- Validate lifecycle audit, runtime-floor compatibility, dependency contracts, Ruff, and focused
  filesystem adapter tests.

Out of scope:

- Importing `di_effect_tooling` from `di_effect_governance`.
- Changing proof command schemas, evidence refs, or command failure semantics.
- Replacing shell command strings in transition evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=governance-proof-process-owner; reuse=extend; change=governance
  filesystem proof commands MUST route raw process primitives through a package-local explicit
  process owner while preserving proof evidence behavior and lifecycle audit enforcement;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/process.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/proof.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py`
  - `tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`

- Interfaces, migrations, or operational risks:

  - No public proof evidence schema changes.
  - No new package dependency from governance to tooling.
  - The process-lifecycle audit remains strict and gains one explicit owner path.
