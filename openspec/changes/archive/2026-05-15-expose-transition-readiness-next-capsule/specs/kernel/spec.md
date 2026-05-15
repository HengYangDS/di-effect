# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Pack Catalog Exposes The Dual Rail Surface

The kernel command plane MUST expose a discovery-only transition pack catalog over the current
governance and capability pack manifests so users and agents can start from profiles, packs, modes,
and evidence rather than package topology.

#### Scenario: readiness can emit a next-slice capsule

- GIVEN `di-effect repo transition readiness` can emit the full readiness payload
- WHEN the caller passes `--capsule`
- THEN the command MUST emit a compact read-only next-slice capsule
- AND the capsule MUST include selected slice id, rail, summary, required closure, current pack
  counts, unsupported runtime actions, target-only boundaries, validation commands, and a next
  action
- AND the capsule MUST NOT execute profiles, proofs, providers, filesystem adapters, branch
  operations, or mutations
