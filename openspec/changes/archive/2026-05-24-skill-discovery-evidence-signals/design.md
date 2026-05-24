# Design: Skill Discovery Evidence Signals

---

## Context

The skill opportunity scanner has two separate jobs:

1. Find explicit ordinary new-skill candidates from unknown `$skill` tokens or named missing-skill
   markers.
1. Find second-order meta-skill signals about managing, evaluating, composing, representing, or
   securing the skill system.

Generic evidence such as "new skill discovery still has gaps" is not an ordinary skill candidate:
there is no subject name, workflow, or owner proposal. It is evidence that the discovery/evaluation
loop may be too weak.

---

## Goals / Non-Goals

**Goals:**

- Preserve the bounded five-family meta-skill taxonomy.
- Classify skill-discovery and self-discovery gap evidence as `evaluate`.
- Keep ordinary `evidence_new_skill` rows limited to explicit skill names.

**Non-Goals:**

- Do not infer arbitrary skill names from prose.
- Do not add a `discover` meta-skill family.
- Do not change activation contracts or proof relation semantics.

---

## Decision

Add narrow English and Chinese discovery-gap phrases to the existing `evaluate` signal group. This
keeps discovery-loop evidence in the same family as trigger accuracy, routing misses, forward tests,
and proof evaluation.

The rule is intentionally phrase-based. It catches retained evidence that names the discovery-loop
problem while avoiding broad extraction from ordinary prose like "we need a database skill".

Exclude generated policy evidence files from the evidence miner. Policy governance facts and logs
copy activation obligations, changed paths, and command text; they are validation artifacts, not
chronicle evidence of skill friction.

---

## Validation

- Add a focused unit test that writes retained evidence containing both English and Chinese
  discovery-gap language with no explicit skill name.
- Confirm `skill-scan --check` remains clean after regenerating artifacts when the check reports
  drift.
- Confirm running policy before `skill-scan` does not create recursive false opportunities.
- Run OpenSpec, docs, focused tests, activation routing, and changed-scope policy.
