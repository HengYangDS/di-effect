# Delta for kernel

---

## ADDED Requirements

### Requirement: Transition Pack Catalog Exposes The Dual Rail Surface

The kernel command plane MUST expose a discovery-only transition pack catalog over the current
governance and capability pack manifests so users and agents can start from profiles, packs, modes,
and evidence rather than package topology.

#### Scenario: public catalog lists both rails

- GIVEN current LTS governance and capability pack builders exist
- WHEN `di-effect repo transition packs` is invoked
- THEN the command MUST list current governance and capability packs through one catalog
- AND the output MUST include each pack id, rail, default mode, subject kinds, contract ids, owner
  surfaces, entrypoint refs, proof ids, evidence sink refs, and metadata
- AND the command MUST state the shared mental model as
  `Declare -> Compile -> Run -> Prove -> Evolve`

#### Scenario: catalog does not imply execution

- GIVEN a pack appears in the transition pack catalog
- WHEN a user, agent, CLI, or MCP surface consumes the catalog
- THEN the catalog MUST be treated as discovery and explanation only
- AND it MUST NOT imply mutation, provider execution, proof execution, rollback, or provider
  persistence unless a follow-up governed runtime path implements those actions
