# Spec: Changed-Scope Proof Graph

---

## Subject: repo.policy.changed_scope

---

## ADDED Requirements

### Requirement: Changed-Scope Proof Graph Pilots Produce Replayable Comparison Evidence

Changed-scope proof graph pilots MUST publish a repo-owned artifact packet and compare the candidate
backend-selected proof closure against the current repo-local changed-scope baseline before the
backend can move beyond advisory status.

#### Scenario: pilot declares the subject artifact packet

- GIVEN a changed-scope proof graph pilot for `repo.policy.changed_scope`
- WHEN the pilot is prepared for advisory execution
- THEN it MUST declare a SubjectCard, RoleMembrane, RuleArtifact, ProofSeed, EvidenceBundle, and
  AgentCapsule
- AND those artifacts MUST keep subject identity, policy meaning, package ownership, Python epoch
  truth, and Chronicle facts outside backend-native metadata

#### Scenario: candidate proof graph is compared with repo-local baseline

- GIVEN the repo-local changed-scope planner emits selected policy gates, selected tests, and
  skipped-target explanations
- WHEN a candidate proof graph backend emits its own selected closure for the same changed scope
- THEN the pilot MUST record both closures in one comparison evidence bundle
- AND the bundle MUST include selected targets, selected tests, skipped targets, false positives,
  false negatives, and rollback path

#### Scenario: false negatives block promotion

- GIVEN a candidate backend misses a policy gate, target, or test selected by the repo-local
  baseline
- WHEN the comparison report is evaluated
- THEN the candidate MUST remain study or advisory
- AND the report MUST identify the missed baseline item before any promotion decision continues

#### Scenario: repo-local planner remains rollback path

- GIVEN the candidate backend fails, is unavailable, or is rejected
- WHEN changed-scope proof execution continues
- THEN the repo-local changed-scope planner MUST remain executable
- AND no public command MAY require the candidate backend for proof closure
