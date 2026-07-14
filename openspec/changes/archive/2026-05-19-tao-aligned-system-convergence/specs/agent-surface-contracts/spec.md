# agent-surface-contracts Spec Delta

## ADDED Requirements

### Requirement: Execution Capsule Carries Tao Convergence

The global execution capsule MUST expose a bounded Tao convergence object so agents can continue
from anchor, coordinate, subject closure, gate graph, evidence, and residual posture without reading
full chat history.

#### Scenario: capsule exposes bounded Tao convergence

- GIVEN `di-effect repo autonomy execution-capsule --output json` is emitted
- WHEN the payload contains current coordination, readiness, extraction corpus, and promotion refs
- THEN it MUST also include a `tao_convergence` object with anchor, coordinate, subject closure,
  gate graph, Chronicle-first evidence, OpenSpec upgrade, and residual evolution summaries
- AND deeper facts MUST remain behind existing owner commands or proof refs

#### Scenario: capsule summary stays compact

- GIVEN `di-effect repo autonomy execution-capsule --output summary` is emitted
- WHEN the Tao convergence payload is present
- THEN the summary MUST include one compact convergence line
- AND it MUST NOT embed full transition pack manifests, proof logs, or extraction corpus path lists
