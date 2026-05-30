# Design: Skill Scan Artifact Self-Ingestion Guard

---

## Decision

Skill opportunity history is a generated projection, not a primary retained evidence stream. The
scanner may keep reading recent snapshots for meta-skill learning signals such as “new skill
discovery still has gaps,” because that is explicitly about the skill system's own behavior.

The scanner must not apply textual existing-skill residual classifiers to those same generated
history snapshots. Existing-skill residual classifiers are for retained external or runtime
evidence, such as `var/evidence` notes, Chronicle projections, hook timing events, and remote CI
facts. Replaying an already-rendered opportunity row from `var/artifacts/skills/history/` creates a
feedback loop.

## Boundary

This change does not remove history snapshots or introduce a new evidence store. It only narrows
which classifiers may run against generated skill opportunity history.
