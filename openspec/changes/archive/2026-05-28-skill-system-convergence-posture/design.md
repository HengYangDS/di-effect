# Design

## Decision

Extend the existing skill opportunity report with a read-only convergence projection. The projection
uses seven MECE residual families:

| Phase | Family                       | Owner                                      |
| ----- | ---------------------------- | ------------------------------------------ |
| 0     | `activation_discovery`       | `di-effect-skill-portfolio-governance`     |
| 1     | `activation_proof_relations` | `di-effect-skill-portfolio-governance`     |
| 2     | `evidence_storage`           | `di-effect-skill-portfolio-governance`     |
| 3     | `gate_layering`              | `di-effect-quality-gate-triage`            |
| 4     | `ci_runtime_evidence`        | `di-effect-ci-runtime-parity-diagnosis`    |
| 5     | `repo_governance_surfaces`   | `di-effect-repo-infrastructure-governance` |
| 6     | `gitlab_project_governance`  | `di-effect-repo-infrastructure-governance` |

Each family emits `closed`, `known_residual`, or `deferred_owned`. The first implementation does not
synthesize unknown rows: if current evidence is insufficient to close a family, the row must still
name an owner and a next gate.

## Reuse

- Reuse the existing skill opportunity rows for activation and evidence residuals.
- Reuse `build_skill_proof_report(...)` for proof, relation, conflict, and closure case posture.
- Reuse the existing storage audit for JSONL projection candidates.
- Reuse the coverage matrix for required-scope and primary-owner closure.
- Reuse GitLab hosted pipeline observation as closeout evidence; the report names the gate but does
  not replace remote CI.

## Tradeoffs

The projection intentionally duplicates a small amount of summary data from scan and proof outputs.
That is acceptable because the projection is derived, bounded, and regenerated. It avoids the larger
cost of a separate convergence registry or a new meta skill.

GitLab project metadata remains provider evidence. The convergence report can route and gate that
surface, but final release closeout still observes hosted GitLab pipelines and any project metadata
commands explicitly.
