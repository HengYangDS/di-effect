# Delta for data-platform

---

## ADDED Requirements

### Requirement: Quant Target Topology Boundary Reports Contract-Only Support

The quant data-platform target topology MUST expose selected target roles, role membranes, deletion
tests, proof obligations, and unsupported execution claims as structured target evidence.

#### Scenario: target topology record preserves role membranes and deletion tests

- GIVEN the selected quant target architecture is read
- WHEN the post-LTS topology boundary payload is built
- THEN the payload MUST include the target architecture `support_claim`
- AND it MUST include role membrane ids and deletion-test coverage
- AND it MUST include evidence refs to the data-platform target architecture and relevant specs

#### Scenario: target contract is not target backend execution

- GIVEN the quant target topology boundary payload exists
- WHEN agents or tests inspect runtime claims
- THEN provider execution, provider persistence, network IO, Rust hot-path runtime, and target
  backend execution MUST remain unsupported
- AND target backend activation MUST require separate adapter implementation and proof evidence
