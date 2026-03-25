# Governance Capability Boundary

---

## Role

`governance` owns the OpenSpec workflow contract for this repository: change lifecycle,
archive authority, capability taxonomy rules, and the policy for extending official
OpenSpec tooling. It also owns the rule that live capability boundary docs act as the
repo-local routing registry for taxonomy decisions.

---

## Primary Invariant

`governance` answers questions about who owns truth, lifecycle, and repository-level
policy. It does not own static code structure, executable proof lanes, or runtime
orchestration behavior.

---

## Routing Question

Use `governance` when the primary rule is about change lifecycle, capability ownership,
live routing registries, official OpenSpec surface reuse, tracked defaults policy, or
document lifecycle.

---

## Sub-capability Registry

| Sub-capability           | Owns when...                                                                                       | Hand off when...                                                                   | Historical Aliases     |
| ------------------------ | -------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------- |
| `change-lifecycle`       | the requirement governs proposal, tasks, active vs archive state, or change progression            | the question is about how a gate runs or is proved (`quality`)                     | -                      |
| `taxonomy-governance`    | the requirement defines capability ownership, live sub-capability registries, split or merge rules, or change splitting by primary invariant | the question is really about package or dependency boundaries (`architecture`)     | -                      |
| `official-surface-reuse` | the requirement decides whether official OpenSpec CLI or generated bridges remain primary          | the question is about runtime bridge behavior or provider coordination (`agentic`) | `spec-driven-process` |
| `defaults-governance`    | the requirement defines tracked default source-of-truth order or override policy                   | the question is about loader implementation or import mechanics (`architecture`)   | -                      |
| `document-lifecycle`     | the requirement governs document status, freshness, review cadence, or lifecycle policy            | the question is about how the freshness or lint gate executes (`quality`)          | -                      |

---

## Excludes

- execution quality or proof of validators themselves (`quality`);
- package, import, and modeling boundaries (`architecture`);
- runtime coordination, provider contracts, and MCP bridge execution (`agentic`).

---

## Promotion Guidance

Promote a governance sub-capability into a top-level capability only when the central
split scorecard passes: independent invariant, proof surface, and cadence or owner, plus
a distinct public contract or failure mode. Do not split governance merely because a tool,
document set, or committee currently happens to own part of the work, and do not weaken
the registry contract by letting one sub-capability label belong to multiple owners.

---

## Merge Guidance

Keep or merge a concern back into `governance` when it still changes with the broader
workflow contract and does not sustain a separate proof lane, owner cadence, or rollback
story. If a proposed change spans multiple independent primary invariants, split the
change instead of broadening one governance route until it becomes ambiguous.
