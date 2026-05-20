## ADDED Requirements

### Requirement: Capsule Advances Past Completed Python 3.12 Epoch Switch

The global execution capsule MUST NOT keep selecting the Python 3.12 switch once the epoch readiness
payload is active and design-prep deferred evidence is empty.

#### Scenario: active epoch selects post-LTS target topology continuation

- GIVEN governance and capability readiness slices have landed
- AND design-prep current-LTS and deferred queues are empty
- AND Python 3.12 epoch readiness reports `active`
- WHEN the global execution capsule selects the next action
- THEN the next action MUST be `open-post-lts-target-topology`
- AND it MUST preserve Rust hot-path runtime, provider execution, and target backend support as
  future governed work until code and proof exist
