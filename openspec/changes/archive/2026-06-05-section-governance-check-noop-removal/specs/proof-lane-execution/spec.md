## MODIFIED Requirements

### Requirement: Section-Governance CLI Config Surfaces Stay Distinct

The section-governance proof-lane entrypoint MUST keep the shared CLI runtime-config surface
distinct from the section-governance policy-config surface so direct help rendering, direct
invocation, and proof-lane composition remain warning-free and unambiguous.

#### Scenario: retired default-check no-op is rejected

- GIVEN an operator invokes the section-governance CLI in its default check mode
- WHEN the operator passes the retired `--check` no-op to `di-effect repo check governance sections`
  or `di-effect repo check governance root-sections`
- THEN the CLI MUST reject the unsupported option
- AND policy-lane command composition MUST invoke the default check mode without emitting that
  retired flag
