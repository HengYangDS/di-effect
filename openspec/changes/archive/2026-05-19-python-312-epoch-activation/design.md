# Design: python-312-epoch-activation

---

## Decision

Python 3.12 activation becomes a first-class epoch readiness record before the destructive switch.
The readiness owner lives under `di_effect_governance.epoch` because the record governs repository
support policy, package floors, compatibility retirement, and extraction corpus evidence promotion.
The command-plane registry exposes it through `di-effect repo epoch python312-readiness`.

This intentionally avoids adding semantic logic to `di-effect-tooling`. The execution capsule may
consume the governance-owned read-only record because tooling is still the current capsule surface,
but the epoch facts are not owned there.

## Readiness Payload

The payload records:

1. root Python policy from `pyproject.toml`;
1. package `requires-python` floors from `packages/*/pyproject.toml`;
1. runtime-floor compatibility boundary presence;
1. extraction corpus deferred post-LTS pack counts and refs;
1. activation gates and blockers;
1. validation commands and next action.

The record is read-only by default. The CLI can write a coordination artifact only when explicitly
called with `--record`.

When invoked from a linked task worktree, the CLI distinguishes code facts from coordination
artifacts: it inspects package floors in the requested checkout root while reading extraction corpus
queued-pack artifacts from the primary checkout root. That keeps task-branch validation aligned with
the shared extraction corpus coordination ledger without mutating the archived extraction evidence
worktree.

## Retired Extraction Corpus Boundary

The archived extraction evidence worktree remains a raw extraction corpus. The epoch payload
consumes only the tracked queued-pack ledger/ref facts and never mutates or promotes extraction
corpus entries. Deferred P312, Rust, data-platform, and backend material stays evidence until a
governed epoch switch opens owner tasks with code and proof.

## Current-LTS Boundary

This slice does not claim Python 3.12 package support. It exposes the blockers that prove why the
current support line is still runtime floor:

1. package floors still allow runtime floor runtimes;
1. `packages/removed runtime package` and `.config/tooling/repo/runtime-floor-policy.toml` still
   exist;
1. provider execution and Rust hot-path runtime are still gated.

## Follow-Up

The next destructive task should consume this readiness record to run a Python 3.12 failure ledger,
switch package floors, retire runtime-floor compatibility surfaces, and only then activate post-LTS
runtime or backend material.
