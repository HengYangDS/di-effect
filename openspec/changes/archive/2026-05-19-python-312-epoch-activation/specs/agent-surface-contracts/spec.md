# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Execution Capsule Carries Tao Convergence

The global execution capsule MUST expose a bounded Tao convergence object so agents can continue
from anchor, coordinate, subject closure, gate graph, evidence, and residual posture without reading
full chat history.

#### Scenario: capsule promotes terminal current-LTS posture into Python 3.12 epoch action

- GIVEN governance and capability current-LTS slices are landed
- AND design-prep has no current-LTS actionable entries
- AND design-prep still has deferred post-LTS entries
- WHEN the execution capsule is emitted
- THEN the capsule MUST include a bounded `python312_epoch` readiness projection
- AND the next action MUST point at opening or executing the governed Python 3.12 epoch transition
- AND the capsule MUST keep design-prep deferred entries visible as quarry evidence rather than
  claiming current-LTS support
