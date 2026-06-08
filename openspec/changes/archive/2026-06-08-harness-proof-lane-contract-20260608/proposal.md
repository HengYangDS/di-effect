# Proposal: Harness Proof Lane Contract

---

## Why

The harness surface map classified every agent-facing surface, but a reader still had to infer what
proof lane covered each surface family. That made "complete harness coverage" too easy to claim from
classification alone.

The map needs a minimal, machine-readable proof lane binding per surface family: enough to prove
each row is under a checked proof surface, without turning proof lanes into a new authority or
pretending that one proof replaces surface-specific behavior tests.

## What Changes

- Advance the agent harness map schema to v4.
- Require every `surface_families` row to carry non-empty `proof_lane_refs`.
- Validate proof lane refs as repository-local artifacts and reject runtime `var/**` refs.
- Project surface proof lane refs and their count through the read-only status report.
- Advance the status report schema to v13.
- Keep the harness trigger-applicability CLI on the canonical changed-scope runtime parser after the
  runtime naming convergence.
- Keep cataloged notebook governance tests on the repository JSON boundary helper so proof policy
  remains green after closeout replay.

## Non-Goals

- Do not make proof lanes own Tao interpretation or OpenSpec lifecycle authority.
- Do not require every surface family to have unique proof refs.
- Do not generate the harness map from multiple sources.
- Do not create or mutate runtime evidence while validating proof refs.
