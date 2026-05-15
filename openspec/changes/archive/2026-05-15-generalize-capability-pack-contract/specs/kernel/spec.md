# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Pack Catalog Exposes The Dual Rail Surface

The kernel command plane MUST expose a discovery-only transition pack catalog over the current
governance and capability pack manifests so users and agents can start from profiles, packs, modes,
and evidence rather than package topology.

#### Scenario: catalog and readiness project capability contracts without executing runtime

- GIVEN current capability pack manifests are available
- WHEN `di-effect repo transition packs --rail capability --output json` or
  `di-effect repo transition readiness --rail capability --output json` is invoked
- THEN the payload MUST include capability-pack contract projections derived from the manifests
- AND the projection MUST remain read-only
- AND the command MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations
