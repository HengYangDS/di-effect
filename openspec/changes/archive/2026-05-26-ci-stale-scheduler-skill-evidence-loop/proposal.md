# Proposal: CI Stale Scheduler Skill Evidence Loop

---

## Summary

Turn the remote GitLab stale `created` pipeline incident into a bounded skill-evidence loop:
structured scheduler facts, emulator proof boundaries, cancel-and-retry recovery evidence, and
actionable meta-skill discovery details.

## Why

The current remote CI evidence parser already routes broad scheduler residuals to
`di-effect-ci-runtime-parity-diagnosis`, but it does not preserve the most decisive facts from the
latest incident: every job stayed `created`, every job had `queued_duration=null`, no runner was
assigned, the runner accepted jobs during the diagnostic retry, and local GitLab emulator proof
showed the hosted job scripts were valid.

The skill discovery loop also classifies generic new-skill discovery gaps as `evaluate` meta-skill
evidence, but text evidence rows do not preserve the matched discovery signal as source detail. That
makes task projection less actionable and forces agents back to chat memory.

## Reuse Decision

`extend`: reuse the existing skill opportunity scanner, remote CI JSONL evidence stream, activation
contract, proof ledger, and CI runtime parity skill. Do not add a new skill, datastore, registry, or
provider API client.

## What Changes

- Preserve scheduler-assignment facts such as null runner assignment and null queued duration in
  remote CI residual source details.
- Preserve source detail for new-skill discovery meta evidence.
- Update CI parity guidance so emulator proof, remote scheduler proof, and cancel/retry recovery
  have distinct evidentiary roles.
- Add proof cases for stale scheduler recovery and skill-discovery detail preservation.

## Out Of Scope

- Adding a GitLab API polling client.
- Replacing JSONL evidence storage.
- Creating a new skill for CI scheduler incidents or skill discovery.
- Changing hosted CI job topology.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-loop; reuse=extend; change=remote CI stale
  scheduler evidence and skill-discovery meta evidence preserve actionable source detail;
  facet:surface=skills
- `proof-lane-execution`: subject=ci-runtime-parity; reuse=extend; change=local emulator proof and
  remote cancel/retry proof are distinct evidence lanes for stale hosted scheduler incidents;
  facet:surface=cli

## Validation

- Focused skill evidence tests.
- Skill scan/proof gates.
- OpenSpec strict validation and archive/live-spec checks.
- Changed-scope policy.
