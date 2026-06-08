# Delta for repo-ontology-governance

---

## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: examples root has semantic public topology

- GIVEN a maintainer inspects the tracked `examples/` tree
- WHEN examples are organized by subject
- THEN core contract examples MUST live under `examples/core/`
- AND pipeline DSL examples MUST live under `examples/pipeline_dsl/`
- AND data-platform examples MUST live under `examples/data_platform/`
- AND notebooks MUST live under the capability root they teach
- AND tracked notebooks MUST be cataloged as interactive references that stay outside workflow proof
  sweeps
- AND data-platform hot-path blueprints MUST remain under `examples/data_platform/`
- AND `examples/__init__.py` MUST remain declaration-only so tooling resolves repo-owned examples as
  a first-party package root before any external `examples` package

#### Scenario: examples root rejects second owner layers

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN top-level roots such as `learning/`, `solutions/`, `fixtures/`, or `production/` MUST NOT be
  introduced as owner surfaces
- AND support helpers MUST remain private to `examples/_runtime/` or the owning capability root
- AND data-platform support helpers MUST live under `examples/data_platform/_runtime/`

#### Scenario: examples root rejects runtime state

- GIVEN tracked files are added or moved under `examples/`
- WHEN their paths are reviewed
- THEN no tracked path MUST live under `examples/var/`
- AND generated runtime output MUST remain under root `var/`
- AND format-selection policy MUST NOT allowlist generated artifact prefixes beneath `examples/`

#### Scenario: examples navigation resolves public entrypoints through semantic leaves

- GIVEN a maintainer opens the tracked examples navigation surfaces
- WHEN `examples/index.md` lists lookup entries for public examples
- THEN the index MUST group entries by the semantic top-level examples subjects
- AND data-platform entries MUST resolve through the canonical `examples/data_platform/` leaves
- AND the index MUST contain a tested catalog projection block derived from the structured examples
  catalog
- AND the index MUST NOT promote private `_...` helper paths as standalone example families
- AND the index MUST NOT represent generated runtime output under `examples/` as authored example
  truth

#### Scenario: examples content exposes current proof boundaries without changing owners

- GIVEN a maintainer opens `examples/README.md`, `examples/index.md`, or `examples/reference.md`
- WHEN those surfaces describe current examples support
- THEN they MUST preserve the semantic top-level subjects `core`, `pipeline_dsl`, and
  `data_platform`
- AND they MUST point runtime output to repository root `var/` rather than `examples/var/`
- AND they MUST describe private `_...` helper paths as implementation support rather than
  standalone example families
- AND they MUST route current support lookup through repo-owned commands and proof boundaries rather
  than through solution, production, fixture, or learning-stage owner layers
- AND public example code names and test stories MUST follow the same semantic subject boundaries
  rather than retaining obsolete posture or lifecycle labels

#### Scenario: examples workflow inventory owns executable proof selection

- GIVEN a maintainer changes public Python examples or example workflow sweep selection
- WHEN `di-effect repo workflow examples` or `di-effect repo workflow data-platform examples`
  resolves executable examples
- THEN the workflow selection MUST come from one package-owned examples catalog
- AND that catalog MUST store each public Python example as one structured record with path,
  top-level subject, semantic leaf, proof kind, workflow-lane flags, e2e opt-in status, and support
  boundary
- AND `examples/index.md` MUST remain the human lookup projection over cataloged public Python
  entrypoints
- AND the index projection MUST include every cataloged public Python entrypoint
- AND default sweep entries, data-platform workflow entries, spec-source entries, and opt-in e2e
  entries MUST remain distinguishable in that catalog
- AND cataloged public Python paths MUST be classified as payload runners, exit-code runners, or
  spec sources through that structured record rather than through parallel hand-maintained
  inventories

#### Scenario: public examples use current subject and proof wording

- GIVEN a maintainer edits public Python examples, interactive notebooks, or private support code
  that emits public example output
- WHEN example source, module docstrings, notebook text, console section titles, or test stories
  describe the example
- THEN they MUST use current semantic subject names and proof boundaries
- AND cataloged public Python examples MUST declare responsibility, usage, and boundary in the
  module docstring
- AND public examples with a `main()` entrypoint MUST return a deterministic payload or explicit
  process exit code
- AND tracked notebooks MUST remain output-free interactive references with current runtime-boundary
  wording
- AND tests that inspect notebook JSON files MUST use the repository JSON boundary helpers rather
  than direct text reads and ad hoc JSON parsing
- AND they MUST NOT retain obsolete architecture, contract-layer, solution-layer, learning-stage,
  production-posture, platform-posture, proof-of-concept, fluent-API, or target-backend labels as
  public example identity

#### Scenario: examples topology proof rejects drift before workflow execution

- GIVEN a maintainer changes tracked files under `examples/`
- WHEN changed-scope proof inspects the examples tree
- THEN only the semantic roots `core/`, `pipeline_dsl/`, `data_platform/`, and `_runtime/` plus
  root-level narrative files MAY exist directly under `examples/`
- AND forbidden roots including `solutions/`, `learning/`, `fixtures/`, `production/`, `_support/`,
  and `var/` MUST fail executable proof
- AND each cataloged Python example path MUST exist under the declared subject root
- AND each cataloged data-platform Python example path MUST resolve through the declared
  data-platform semantic leaf

#### Scenario: public examples derive console output scope from module identity

- GIVEN a cataloged public Python example emits console output through the examples runtime helper
- WHEN changed-scope proof inspects the example source
- THEN the public example MUST use the module-derived `example_module_output(__name__)` helper
- AND the public example MUST NOT call `example_output(...)` with a hand-written output scope
- AND payload summary entrypoints MAY continue using payload-summary helpers at `__main__`
  boundaries
