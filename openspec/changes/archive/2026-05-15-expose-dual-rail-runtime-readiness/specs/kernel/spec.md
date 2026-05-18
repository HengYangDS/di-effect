# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Pack Catalog Exposes The Dual Rail Surface

The kernel command plane MUST expose a discovery-only transition pack catalog over the current
governance and capability pack manifests so users and agents can start from profiles, packs, modes,
and evidence rather than package topology.

#### Scenario: readiness projection reports current support and gaps

- GIVEN current governance and capability transition pack manifests exist
- WHEN `di-effect repo transition readiness` is invoked
- THEN the command MUST emit a read-only readiness projection derived from those pack manifests
- AND the projection MUST report current profile, plan, run, workcell, local proof/evidence, and
  capsule support separately from unsupported provider, mutation, rollback, block, and auto support
- AND the projection MUST include next implementation slices for adapter-backed observe/advise,
  mutation-gate promotion, and target-topology activation

#### Scenario: readiness projection is not execution authority

- GIVEN a pack appears in the readiness projection
- WHEN a user, agent, CLI, or MCP surface consumes that projection
- THEN the projection MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations
- AND it MUST NOT imply provider execution, provider persistence, rollback, block, or auto support
  until follow-up governed changes implement those runtime paths
