# Delta for ir-governance

---

## MODIFIED Requirements

### Requirement: Terminal IR Families Are Machine-Readable

The terminal architecture MUST expose the full system, shared, and capability IR taxonomy as
machine-readable contract records rather than prose-only design intent, and the reusable IR-family
record shape MUST live in shared contracts rather than a terminal-local tooling record.

#### Scenario: terminal IR taxonomy covers both rails

- GIVEN terminal architecture contract records are built
- WHEN the IR-family set is validated
- THEN it MUST include `IntentIR`, `SubjectGraphIR`, `PolicyIR`, `OpenSpecChangeIR`,
  `ProofGraphIR`, `TransitionPlanIR`, `RolePlanIR`, `HandoffIR`, `ChronicleFactIR`,
  `DataSourceIR`, `DatasetIR`, `PipelineGraphIR`, `QueryIR`, `ExecutionIR`, `FeatureIR`,
  `LabelIR`, `TrainingIR`, `ModelIR`, `BacktestIR`, `SignalIR`, `PortfolioRiskIR`,
  `ServiceBoundaryIR`, `CarrierPublicationIR`, `NativeHotPathIR`, and `EvidenceIR`
  equivalents
- AND the set MUST include both system and capability rail records
- AND each IR family MUST name allowed backends and forbidden ownership

#### Scenario: shared IR family record validates reusable taxonomy facts

- GIVEN terminal architecture, proof packs, provider-boundary checks, or capability topology records
  publish IR-family facts
- WHEN an IR-family row is projected or validated
- THEN the row MUST use the shared IR-family contract record
- AND the row MUST expose schema version, family id, rail, ownership description, allowed backends,
  and forbidden ownership
- AND duplicate family ids, missing required ids, unsupported rails, empty ownership, empty allowed
  backends, or empty forbidden ownership MUST fail validation

#### Scenario: query IR remains a bounded relational segment

- GIVEN terminal IR-family records include `QueryIR`
- WHEN allowed backends are inspected
- THEN Ibis, Substrait, SQLGlot, DuckDB, DataFusion, and DolphinDB SQL/script MAY appear as
  `QueryIR` backends
- AND those backends MUST NOT be treated as the universal owner of all terminal IR families
