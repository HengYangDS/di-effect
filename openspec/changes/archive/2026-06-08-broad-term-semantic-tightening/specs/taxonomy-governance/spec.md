## MODIFIED Requirements

### Requirement: Canonical Subject Owners Stay Singular Across Code And Docs

The repository MUST keep one canonical owner surface per subject across package and documentation
topology, and repeated helpers or repeated explanation surfaces MUST converge or retire before new
owners are introduced.

#### Scenario: broad naming tokens require a subject

- GIVEN active repository docs, metadata, or generated navigation introduce names containing broad
  tokens such as support, helper, common, utils, manager, handler, service, reference, source, or
  final
- WHEN taxonomy governance evaluates the name
- THEN the surrounding name MUST identify the exact owner, role, lifecycle state, or domain subject
- AND unstable lifecycle terms such as `final` MUST be replaced with a concrete closure,
  verification, baseline, or release state when used in active paths
