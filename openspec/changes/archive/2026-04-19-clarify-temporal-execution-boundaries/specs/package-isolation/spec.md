# Delta: Package Isolation

## ADDED Requirements

### Requirement: Worker-Fabric Concepts Live In Worker-Owned Namespaces

Governed orchestration code MUST place durable worker-fabric concepts under worker-owned namespaces
instead of placing them under external platform-adapter namespaces.

#### Scenario: Temporal worker-domain helper moves out of platform adapters

- GIVEN a `di-effect-orchestration` module defines Temporal workflow names, retry policy, schedule
  metadata, or runtime-fact normalization for the governed repo runtime
- WHEN maintainers assign that module to a package family
- THEN it MUST live under a worker-owned namespace such as `di_effect_orchestration.workers`
- AND it MUST NOT stay in a namespace reserved for external platform adapters

#### Scenario: consumers import the worker namespace directly without alias residue

- GIVEN tracked scripts, tests, or runtime loaders need the Temporal worker-domain helper
- WHEN maintainers update those imports
- THEN they MUST import the worker-owned namespace directly
- AND the repository MUST NOT keep a forwarding alias module only to preserve the previous adapter
  namespace
