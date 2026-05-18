# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Governance Proof Commands Use Explicit Process Owners

Governance filesystem proof lanes that execute local proof commands MUST route raw process
primitives through one package-local explicit process owner, MUST keep proof selection and evidence
writing outside that process owner, and MUST keep lifecycle audit enforcement strict for direct
process primitive use outside approved owner surfaces.

#### Scenario: proof runner delegates command execution to the process owner

- GIVEN `CommandProofRunner` runs an explicit proof command
- WHEN it executes the command
- THEN the filesystem proof adapter MUST delegate raw process execution to the governance filesystem
  process owner
- AND the proof adapter MUST preserve the command-result evidence schema, command text, return code,
  stdout, stderr, and timeout marker behavior
- AND the governance package MUST NOT import `di_effect_tooling` to execute the command

#### Scenario: process lifecycle audit allows only the explicit governance owner

- GIVEN the process-lifecycle audit scans governance package files
- WHEN a raw subprocess or OS process primitive appears outside the explicit governance filesystem
  process owner
- THEN the audit MUST report the direct process primitive
- AND the audit MAY allow the explicit governance filesystem process owner as a runtime owner
  without weakening process-lifecycle checks for other files
