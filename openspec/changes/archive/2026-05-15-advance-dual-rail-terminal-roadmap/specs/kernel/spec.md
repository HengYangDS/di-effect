# Delta for kernel

---

## ADDED Requirements

### Requirement: Transition Runtime Provides Workcell-First Context

The transition runtime MUST provide a compact workcell projection as a first-class consumption
surface for humans and agents.

#### Scenario: workcell command emits compact transition context

- GIVEN a governance or capability transition profile is ready
- WHEN the operator invokes the workcell surface
- THEN the command MUST emit a compact payload with model, rail, pack, profile, mode, effect level,
  plan id, run id, status, subject refs, contract refs, proof ids, evidence refs, Chronicle event,
  provider membrane, and side-effect semantics
- AND it MUST build that payload from the same transition planning/run records as the full run
  payload

### Requirement: Current LTS Keeps P312 Preparation Non-Executable

The kernel MUST keep Python 3.12+ target architecture preparation separate from current current runtime line
implementation.

#### Scenario: target engines remain downstream in current-LTS profile scenarios

- GIVEN a profile scenario mentions the quant data-platform target domain
- WHEN current-LTS CLI or JSON output describes support
- THEN it MUST state that current support is profile-driven planning plus local proof/evidence
  closure
- AND it MUST NOT claim SeaTunnel, DolphinDB, Temporal, OpenMetadata, OpenLineage, Pants, Dagger, or
  Python 3.12+ execution support unless a current implementation and proof exist
