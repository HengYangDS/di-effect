# Delta for data-platform

---

## MODIFIED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: capability readiness keeps target engines behind the gate

- GIVEN current data-pipeline, compiled-orchestration, and orchestration-projection pack manifests
  are available
- WHEN `di-effect repo transition readiness --rail capability` is invoked
- THEN the readiness payload MUST classify those repo-owned packs as current LTS capability support
- AND it MUST classify target engines, target platform centers, provider execution, and provider
  persistence as not current support unless tracked code and proof lanes implement them
- AND quant/data-platform scenarios MUST remain capability-pack support claims before vendor or
  target-backend execution claims
