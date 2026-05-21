# Design: Require Skill Eval Case Kind Coverage

---

## Context

`skills/<skill>/eval.yaml` is the retained behavior-proof surface for high-impact skill guidance.
The existing validators already understand four case kinds, but they do not require a present
contract to include every kind. That lets a contract look covered while omitting one lifecycle lane.

---

## Goals / Non-Goals

**Goals:**

- Make lifecycle case-kind coverage a hard invariant for present eval contracts.
- Keep the required-kind list and missing-kind calculation in one shared module.
- Preserve the split between structural opportunity scanning and static eval reporting.

**Non-Goals:**

- Execute eval prompts.
- Create new eval contracts for optional skills.
- Move routing coverage authority away from activation contracts.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The existing `agent-surface-contracts` capability owns skill contract and opportunity-scan
    invariants.

- Repo-local extensions retained:

  - `skill-scan` remains the structural skill portfolio scanner.
  - `skill-eval` remains the static behavior-proof report builder.

- Rejected parallel workflow:

  - A separate eval lifecycle scanner was rejected because it would duplicate both YAML parsing and
    contract-shape policy. The existing validators can share one required-kind helper.

---

## Decisions

- Define required case kinds in `skill_eval.contract`, adjacent to the allowed case-kind set.
- Reuse one `missing_eval_required_case_kinds` helper from both `skill-scan` and `skill-eval`.
- Emit one deterministic finding per contract with a comma-separated missing-kind list. This keeps
  rows stable without inventing per-kind issue names or weight entries.
- Keep missing required kinds as failing findings, not warnings, because incomplete lifecycle
  coverage means a present behavior-proof contract is materially incomplete.
- Normalize contract-level skill-eval finding ids by omitting empty `case_id` segments.

---

## Risks / Trade-offs

- Existing partial eval contracts will fail closeout. Mitigation: all tracked repo contracts already
  include the four lifecycle kinds, and focused tests cover partial contracts.
- A single finding may hide per-kind counts. Mitigation: the message names every missing kind, and
  the issue id remains stable for tasking and weighting.

---

## Migration Plan

- Add the shared required-kind helper.
- Wire `skill-scan` and `skill-eval` to report missing lifecycle case kinds.
- Update skill-evolution guidance and the live requirement delta.
- Run focused unit, opportunity, OpenSpec, docs, layout, import, and policy checks before archive.

---

## Open Questions

- None.
