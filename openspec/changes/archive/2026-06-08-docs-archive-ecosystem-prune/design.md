# Design: Docs Archive Ecosystem Prune

---

## Context

The ecosystem planning archive is historical evidence, not current authority. It still matters
because several active references point to the main plan, alignment checklist, closed-loop
checklist, and architecture progress ledger. The micro-fragments under the same packet family are
different: they are short chapter slices from the archived plan and add more physical navigation
surface than evidence value.

---

## Selection Rule

Compress an archived planning fragment when all of these are true:

1. it is archived and not source-of-truth;
1. it is a small chapter fragment of a larger retained archive packet;
1. its facts can be preserved under a section in a consolidated ledger;
1. active authority lives in specs, decisions, guides, package docs, or retained higher-value
   archive records; and
1. old paths can be represented through `docs/_meta/redirects.toml`.

Do not compress a historical file when it is a primary evidence record, a progress ledger, a
checklist with active reference value, or a known external proof target.

---

## Compression Target

`eco-027-ecosystem-fragment-ledger.md` is an archived evidence ledger. It is not a new lifecycle
state or current authority surface. It exists to hold low-granularity historical facts from deleted
micro-fragments so the docs tree can shrink without losing local evidence.

The retained ledger sections use the old fragment titles as anchors. Redirects route each deleted
fragment path to the corresponding section.

---

## Kept Records

The following records stay as separate files because they carry higher-value evidence or external
reference value:

- `eco-001-ecosystem-plan.md`
- `eco-002-ssot-alignment-checklist.md`
- `eco-003-closed-loop-checklist.md`
- `eco-004-architecture-map-and-progress-ledger.md`
- `eco-005-ecosystem-plan-appendix.md`
- `eco-006-executive-summary.md`
- `eco-011-core-dependency-policy.md`
- `eco-012-core-scope-di-effect-core.md`
- `eco-013-stdlib-scope-di-effect-stdlib.md`
- `eco-014-extension-panorama-full-ecosystem.md`
- `eco-022-expert-committee-review-summary.md`
- `eco-023-multi-agent-coordination-roadmap.md`
- `eco-025-next-actions.md`

---

## Risks / Trade-offs

- Old direct links could break if redirects are incomplete. The change therefore updates both the
  main ecosystem plan index and redirect metadata.
- Registry row count drops, which is desirable for physical noise but means old fragment document
  IDs no longer appear as first-class records.
- The ledger is still historical evidence. Current action must continue to route through OpenSpec,
  ADR/DEC, guides, and package owner surfaces.
