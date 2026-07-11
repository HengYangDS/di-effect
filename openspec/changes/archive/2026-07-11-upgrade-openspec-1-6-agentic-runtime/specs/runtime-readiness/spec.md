# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Agentic OpenSpec Runtime Supply Is Version-Governed

The repository MUST declare OpenSpec `1.6.0` in both the agentic Docker default
and tracked tools environment, and the agentic runtime readiness checker MUST
reject either source when it does not match the required version.

#### Scenario: Tracked agentic runtime supply is current

- GIVEN the agentic Dockerfile and tools environment example are present
- WHEN `di-effect repo check runtime agentic-toolchain` evaluates tracked
  runtime supply
- THEN the Docker default and
  `DI_EFFECT_AGENTIC_OPENSPEC_VERSION` MUST both equal `1.6.0`
- AND the check MUST report a version-specific issue when either value differs
