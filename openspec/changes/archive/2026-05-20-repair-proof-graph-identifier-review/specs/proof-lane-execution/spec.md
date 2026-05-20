# Spec: Changed-Scope Proof Graph Identifier Review

---

## Subject: repo.policy.changed_scope

---

## ADDED Requirements

### Requirement: Changed-Scope Proof Graph Uses Reviewed Authority Keys

Changed-scope proof graph packets MUST use reviewed structured authority identifiers for repo-owned
rule artifact authority refs.

#### Scenario: rule artifact authority key is reviewed

- GIVEN a changed-scope proof graph packet emits a RuleArtifact section
- WHEN the packet names the repo-owned rule artifact authority
- THEN the key MUST be `canonical_authority_ref`
- AND the packet MUST NOT expose unreviewed generic owner suffix keys
