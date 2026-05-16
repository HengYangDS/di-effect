# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Push Command Text Uses Command-Plane Registry Builders

Strict push proof lanes MUST derive public command display text in changed command surfaces from the
tracked command-plane registry rather than hard-coded command strings.

#### Scenario: strict push command-literal repair keeps parser text registered

- GIVEN a changed command surface needs default parser command text
- WHEN strict branch publication evaluates command-literal governance
- THEN that command text MUST be built from the registered semantic tool id
- AND the public command path MUST remain synchronized with the command-plane registry
