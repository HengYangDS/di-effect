# Design: Skill Hook Timing Owner Routing

## Boundary

Hook timing events describe local proof-lane latency. They can weaken feedback-loop quality, but
their first owner is the quality-gate triage surface because the corrective action is gate
selection, gate cost classification, cache posture analysis, or policy-lane tuning.

The skill portfolio remains owner only for evidence that directly concerns skill behavior:
activation misses, wrong skill triggers, skill proof gaps, skill lifecycle drift, representation
gaps, or explicit meta-skill markers.

## Mechanism

- Keep parsing approved hook timing files as JSONL.
- Keep using the latest parseable top-level `budget_exceeded` row as the only live residual.
- Keep matching bounded policy timing context.
- Emit `evidence_existing_skill` for `di-effect-quality-gate-triage`.
- Use an issue name that names the residual directly, not a generic meta-skill family.

## Validation

- Update focused hook timing tests.
- Run skill-scan and skill-proof checks.
- Run OpenSpec validation and changed-scope policy.
