# Proposal: control-plane-session-conflict-alias-removal

---

## Why

The single-writer runtime now treats active writer leases as the blocking authority and keeps
process/session discovery as diagnostics only. The runtime still exposed
`describe_shared_checkout_session_conflict`, a compatibility wrapper for older session-guard callers
that forwarded to `describe_shared_checkout_writer_conflict`.

Keeping that wrapper leaves a retired authority shape in active source: callers can still ask for a
"session conflict" even though process presence no longer owns checkout mutation. The active surface
should expose the canonical writer-conflict entrypoint only, with residue-boundary coverage
preventing the retired alias from returning.

---

## What Changes

In scope:

- Remove the `describe_shared_checkout_session_conflict` compatibility wrapper from the
  control-plane runtime session module.
- Update runtime tests to call `describe_shared_checkout_writer_conflict` directly.
- Extend residue-boundary to reject active source that reintroduces the retired session-conflict
  alias or its compatibility-wrapper wording.

Out of scope:

- Removing process/session discovery or diagnostics used by single-writer reports.
- Changing writer-lease conflict semantics, stale lease handling, or process termination behavior.
- Rewriting archived OpenSpec history or negative tests that preserve forbidden-surface evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=single-writer-runtime-surface; reuse=extend; change=single-writer
  runtime exposes the canonical writer-conflict entrypoint without the retired session-conflict
  compatibility alias; facet:surface=control-plane; facet:consumer=agent
- `proof-baseline`: subject=active-epoch-residue; reuse=extend; change=residue-boundary rejects
  active control-plane session-conflict alias markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.control_plane.runtime.sessions`
  - residue-boundary governance proof
  - focused runtime and residue-boundary tests

- Validation:

  - focused session runtime and residue-boundary tests
  - single-writer focused policy tests
  - residue-boundary and retired-term governance proofs
  - OpenSpec validation and archive layout checks
