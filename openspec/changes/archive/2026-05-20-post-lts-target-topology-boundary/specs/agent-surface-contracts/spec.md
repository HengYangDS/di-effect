# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Execution Capsule Projects Post-LTS Target Topology Boundary

The global execution capsule MUST expose a bounded post-LTS target topology boundary ref after the
Python 3.12 epoch is active and extraction queues are closed.

#### Scenario: capsule next action cites structured topology blockers

- GIVEN the Python 3.12 epoch is active
- AND current-LTS extraction queues are closed
- AND no deferred extraction corpus pack is selected
- WHEN the execution capsule is emitted
- THEN the capsule MUST include a `post_lts_target_topology` ref
- AND the next action MUST cite the target topology boundary authority and blocker refs
- AND the capsule MUST NOT claim provider execution, target backend execution, or Rust hot-path
  runtime support

#### Scenario: capsule summary remains compact

- GIVEN the execution capsule includes post-LTS target topology status
- WHEN summary output is emitted
- THEN it MUST include one bounded target-topology line
- AND deep refs MUST point agents to coordination, readiness, capability, extraction corpus, Python 3.12,
  promotion-readiness, and target-topology evidence
