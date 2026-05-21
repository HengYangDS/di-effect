# Proposal: Require Skill Eval Case Kind Coverage

---

## Why

The skill portfolio now has `eval.yaml` contracts for tracked shared and repo-local skills, but the
contract validator still treats lifecycle case kinds only as allowed values. A contract can pass
while proving positive activation and closeout but omitting boundary or negative-control behavior.

This weakens the self-evolution loop: the system can report full eval coverage while leaving the
most important activation mistakes untested. The next increment should make lifecycle coverage a
machine-enforced invariant.

---

## What Changes

In scope:

- Require every present `skills/<skill>/eval.yaml` contract to include positive, negative, boundary,
  and closure case kinds.
- Emit deterministic `skill-scan` opportunity rows and `skill-eval` failing findings when a present
  eval contract omits a required kind.
- Keep the required-kind list in one shared eval-contract module and reuse it from both validators.
- Update skill-evolution guidance so retained eval contracts describe this as a gate.

Out of scope:

- Executing prompts or validation commands.
- Replacing activation contracts as the routing coverage SSOT.
- Requiring `eval.yaml` for every skill beyond the existing coverage posture rules.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-eval-contract-lifecycle-coverage; reuse=extend;
  change=present skill eval contracts MUST cover positive, negative, boundary, and closure case
  kinds with deterministic scan and eval findings when kinds are missing; facet:surface=skills,cli;
  facet:lifecycle=validation,runtime

---

## Impact

- Affected code/tests:

  - skill eval contract and report modules
  - opportunity command module and tests
  - skill-evolution guidance

- Interfaces, migrations, or operational risks:

  - Existing complete eval contracts remain compatible.
  - Incomplete present eval contracts now produce failing closeout findings.
  - Report finding ids for contract-level skill-eval findings no longer contain empty `::` segments.
