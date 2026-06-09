# agent-surface-contracts Spec Delta

## MODIFIED Requirements

### Requirement: Agent Continuation Surfaces Expose Repair Posture

Agent continuation surfaces MUST expose compact repair posture for repeated local setup and strict
publication failures.

#### Scenario: continuation payloads distinguish effective readiness from fail-closed payloads

- GIVEN the execution capsule reads a fail-closed promotion-readiness payload without running checks
- AND a latest promotion-readiness proof may be missing, stale, fresh-passed, or fresh-blocked
- WHEN the capsule projects the agent-facing continuation summary
- THEN it MUST expose a bounded effective readiness state that distinguishes `not-run`,
  `stale-proof`, `fresh-ready`, and `fresh-blocked`
- AND it MUST NOT describe a fresh passed proof as a failed proof merely because the read-only
  payload intentionally skipped checks

#### Scenario: continuation payloads expose one local setup posture

- GIVEN local setup surfaces include host env, local artifact sinks, proof sink, and report roots
- WHEN promotion-readiness or the execution capsule emits a bounded continuation view
- THEN the view MUST include blocking setup count, advisory setup count, and bounded repo-owned
  repair commands
- AND missing ignored local artifact directories MUST remain advisory until a corresponding gate
  fails

### Requirement: Execution Capsule Carries Tao Convergence

The global execution capsule MUST expose a bounded Tao convergence object so agents can continue
from anchor, coordinate, subject closure, gate graph, evidence, and residual posture without reading
full chat history.

#### Scenario: capsule keeps OpenSpec upgrade and post-LTS packs out of current-LTS mechanism claims

- GIVEN the current-LTS governance and capability rails are landed
- AND extraction corpus contains only deferred post-LTS entries
- WHEN the capsule reports Tao convergence and next action
- THEN current-LTS iteration mechanisms MUST NOT claim OpenSpec version upgrade, target backend
  execution, or deferred post-LTS pack implementation
- AND those residuals MUST remain visible as bounded deferred taxonomy coordinates or residuals
