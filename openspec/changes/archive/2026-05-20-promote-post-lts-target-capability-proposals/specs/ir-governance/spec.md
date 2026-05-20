# Spec: Execution IR Stack

---

## Subject: execution-ir-stack

---

## ADDED Requirements

### Requirement: Explicit Execution IR Stack

The IR governance model MUST define explicit execution artifacts for the selected target path.

#### Scenario: execution ir is explicit

- GIVEN a pipeline is compiled or exported for execution
- WHEN runtime-ready artifacts are generated
- THEN the execution layer MUST distinguish transition, ingest, warehouse execution, bounded Python
  compute, quality, metadata emission, and service projection artifacts
- AND those artifacts MUST remain downstream from semantic IR rather than replacing it

### Requirement: Substrait Logical Boundary

Substrait MUST remain logical-only on the selected target architecture path.

#### Scenario: substrait remains logical only

- GIVEN a relational step emits `QueryIR`
- WHEN the platform binds that step to execution
- THEN the emitted Substrait payload MUST remain a logical semantic artifact
- AND DolphinDB execution MUST continue through DolphinDB-native execution artifacts rather than by
  forcing DolphinDB to execute Substrait directly

### Requirement: Selected Framework Role Membranes

Selected framework integrations MUST sit behind explicit role membranes.

#### Scenario: selected framework has role membrane

- GIVEN a framework is selected as a primary, fallback, projection, helper, or compatibility surface
- WHEN the platform records its role in target architecture or implementation planning
- THEN the role record MUST define canonical inputs, generated or runtime outputs, proof
  obligations, fallback path, warm alternate, cold exit substrate, forbidden ownership, and deletion
  test
- AND repo-owned contracts, IR, and evidence MUST remain recoverable if the framework is replaced

### Requirement: No Wrapper Empire Around Selected Frameworks

Selected framework integrations MUST stay thin around repo-owned artifacts and MUST NOT become local
shadow frameworks for generic platform mechanisms.

#### Scenario: selected framework is integrated through thin membrane

- GIVEN a selected upstream role anchor already covers ingest, workflow, metadata, build, dataframe,
  SQL, scheduler, or protocol mechanics
- WHEN implementation adds repo-owned code around that tool
- THEN the repo code MUST be limited to contracts, IR, lowering, membranes, projections, evidence,
  continuity drills, or proof harnesses
- AND it MUST NOT recreate the upstream tool's generic platform mechanism as a competing local
  framework
