# Proposal: terminal-architecture-landing

---

## Why

The terminal blueprint now defines the intended end state: a dual-rail Tao Kernel Compiler using
repo-owned DI-Effect semantics, typed IR, role membranes, evidence, and Chronicle facts. That design
must become executable architecture data before implementation continues. Otherwise framework
selection will keep drifting between local opinions, prose plans, and optional dependency profiles.

The repository already has a data-platform target topology contract. This change adds the first
repo-level terminal architecture contract so Pants, Dagger, Rust hot paths, carrier formats, and
data backends enter as role membranes with explicit ownership, proof, performance, token, fallback,
and deletion-test obligations.

---

## What Changes

In scope:

- Add a read-only terminal architecture contract under package-owned architecture runtime tooling.
- Encode the initial terminal IR-family taxonomy for system, shared, and capability rails.
- Encode first selected framework membranes for Pants, Dagger, Rust hot path, Arrow, Parquet, Zarr,
  SeaTunnel, and DolphinDB.
- Add validation rules that block missing deletion tests, forbidden ownership, owner domains,
  token/performance notes, and current-support claims without promotion evidence.
- Add a bounded target-framework overclaim detector for active docs.

Out of scope:

- Executing Pants, Dagger, Rust, SeaTunnel, DolphinDB, or carrier backends.
- Promoting target-design membranes into current support.
- Replacing the data-platform target topology owner.
- Adding a new flat provider registry or optional dependency group.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ir-governance`: subject=terminal-architecture-contract; reuse=extend; change=terminal IR family
  and selected-framework membrane records must be machine-readable and validation-backed;
  facet:surface=schema; facet:consumer=agent
- `data-platform`: subject=terminal-framework-membranes; reuse=extend; change=SeaTunnel, DolphinDB,
  Arrow, Parquet, Zarr, and Rust hot-path target roles must remain target-design membranes until
  proof and promotion evidence exists; facet:support_status=target-design

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.architecture.runtime.terminal_contract`

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Affected specs:

  - `ir-governance`
  - `data-platform`

- Validation:

  - focused terminal contract tests
  - Ruff and format checks on touched Python
  - OpenSpec validation
