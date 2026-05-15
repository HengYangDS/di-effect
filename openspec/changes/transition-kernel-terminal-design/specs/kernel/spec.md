# Delta for kernel

---

## ADDED Requirements

### Requirement: Kernel Defines One Universal Transition Substrate

The repository kernel MUST define governance and capability work as profiles over one transition
substrate rather than as separate semantic kernels.

#### Scenario: governance and capability share the same transition chain

- GIVEN a governance transition or a capability transition is authored
- WHEN the transition is normalized for planning, execution, proof, or memory
- THEN it MUST be explainable through:
  `intent -> subject -> contract -> artifact or IR -> plan -> Effect or Computation -> backend -> evidence -> Chronicle -> evolution`
- AND governance and capability distinctions MUST describe subject ownership and profile behavior
  rather than separate metaphysics

#### Scenario: public experience compresses internal topology

- GIVEN a user wants to govern a repo, govern another project, or run a capability pack
- WHEN they enter through CLI, MCP, docs, or Python API
- THEN the primary experience MUST be expressible as `Declare -> Compile -> Run -> Prove -> Evolve`
- AND package topology, carrier files, and backend-specific payloads MUST remain advanced
  inspection surfaces rather than first-contact concepts

### Requirement: Current Epoch Keeps LTS Topology Separate From Terminal Topology

The kernel MUST keep py36+ LTS implementation truth separate from P312 terminal target design until
an explicit activation gate changes the Python floor and package topology.

#### Scenario: terminal package names stay target design before Gate B

- GIVEN a design names terminal packages such as `di-effect-kernel`, `di-effect-artifacts`,
  `di-effect-control`, `di-effect-proof`, `di-effect-agents`, or `di-effect-dev`
- WHEN current LTS implementation work is planned
- THEN those names MUST remain target design
- AND the current implementation MUST keep using existing package owners unless a governed
  py36-compatible slice moves semantics without changing the Python floor

#### Scenario: target frameworks do not become LTS support claims

- GIVEN target design names modern backends or frameworks such as Pants, Dagger, CEL, CUE,
  SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, or a Python `>=3.12` toolchain
- WHEN docs, specs, CLI output, or tests describe current support
- THEN they MUST classify those choices as target design, pilot, or membrane candidates unless
  current code and proof show active support
- AND current py36+ code MUST NOT depend on P312-only syntax or APIs

### Requirement: Terminal Objects Require Evidence And Deletion Arguments

New first-class kernel objects MUST either preserve an existing anchor, remove an older mechanism,
cap a real cost, or express a missing semantic category with executable proof.

#### Scenario: new object proposal records deletion or cost reduction

- GIVEN a design proposes a durable object such as `RolePlan`, `HandoffPacket`, `EvidenceBundle`,
  `ArtifactEnvelope`, or `ProjectProfile`
- WHEN the object is added to kernel, contracts, governance, capability, or agent surfaces
- THEN the proposal MUST state what complexity, carrier, prompt context, runtime duplication, or
  backend coupling the object removes or caps
- AND the object MUST include an owner and proof closure before implementation promotion

### Requirement: Governance Runtime Completeness Is Not Overclaimed

The kernel MUST distinguish planning support from full governance runtime support.

#### Scenario: planning Effect does not imply full runtime

- GIVEN governance code can build a `GovernancePlan`
- WHEN docs, CLI output, or design artifacts describe governance support
- THEN they MUST NOT claim complete runtime support until scanning, mutation or advice, proof
  execution, evidence publication, Chronicle persistence, and projection publication have a
  governed path
- AND observe, advise, block, and auto modes MUST be described separately
