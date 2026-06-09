# Spec: Kernel Python Target Architecture

---

## Subject: python-target-architecture

---

## ADDED Requirements

### Requirement: Python 3.12 Target Architecture

The active repository target architecture MUST assume Python `>=3.12` and MUST treat legacy
compatibility surfaces as migration residue rather than equal-authority design targets.

#### Scenario: active target runtime is Python 3.12 plus

- GIVEN maintainers define new architecture or migration work
- WHEN they choose runtime assumptions or new dependency surfaces
- THEN they MUST optimize for Python `>=3.12`
- AND they MUST NOT add new design work solely to preserve pre-floor Python-era compatibility

### Requirement: Role Algebra Module Layout

Implementation lanes in the target architecture MUST classify new or moved code by the repo-wide
role algebra before code work starts and MUST NOT encode hidden hierarchy in suffix-heavy filenames
or module names.

#### Scenario: module placement follows role algebra

- GIVEN a lane proposes a new package, module, app, crate, action, stack, DSL, or framework binding
- WHEN the lane defines its implementation plan
- THEN it MUST classify the touched family as owner, artifact, lowerer, surface, membrane,
  projection, or proof
- AND it MUST record whether the existing owner can absorb the concern before creating a new unit
- AND it MUST choose a semantic cluster, owner slice, or role membrane instead of creating an
  unbounded suffix-chain name

### Requirement: Mechanism Before Instance

Repeated implementation pressure MUST be resolved as a reusable mechanism or retired overlap before
local one-off code is added.

#### Scenario: repeated pattern does not create local mini framework

- GIVEN a lane observes repeated state, flow, pipeline, docsops, CI, ingest, metadata, compute, or
  scheduler logic
- WHEN it proposes implementation work
- THEN it MUST first evaluate existing owners, shared artifacts, selected framework anchors, and
  role membranes
- AND it MUST NOT introduce a repo-local mini-framework when a selected upstream role anchor plus a
  thin membrane can satisfy the generic mechanism

### Requirement: Cognitive Economy Gate

New languages, DSLs, module systems, framework-owned ontologies, and toolchain surfaces MUST prove
net simplification before promotion.

#### Scenario: new surface proves cognitive economy

- GIVEN a lane proposes a new language, DSL, schema calculus, framework ontology, module system, or
  toolchain surface
- WHEN the surface is reviewed
- THEN the proposal MUST name formatter, validator, IDE or editor support, CI gate, agent
  readability posture, and downgrade path back to repo-owned artifacts
- AND it MUST prove that the new surface removes more enduring complexity than it adds across
  implementation, review, onboarding, recovery, and human-plus-agent operation
