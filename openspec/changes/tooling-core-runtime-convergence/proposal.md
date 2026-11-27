# Proposal: Derive The Repository From Its Product

## Why

di-effect is a Python library family: a dependency-injection container with an effect algebra, and a
data-platform kit built on it. Measured at `f3b839840`, 81% of its source and three quarters of its tests
govern the repository itself, are consumed only by its own gates, hooks and pipelines, and duplicate what
ETHOS, to which the repository is bound, owns natively. Repairing that machinery owner by owner, as this
Change first set out to do, keeps alive what should not exist and cannot reach a passing governance audit.

## What Changes

- **BREAKING** The distributions `di-effect-tooling` and `di-effect-contracts` are removed, with every
  `di-effect` command except `init`, `doctor`, `resources` and `orchestration task invoke`.
- **BREAKING** The distributions `di-effect-surface`, `di-effect-ai` and `di-effect-security`, which
  nothing imports, are removed.
- **BREAKING** `di_effect_contracts.events` moves to `di-effect-adapters`; the governance kernel and epoch
  modules and the runtime-plan bridges are removed.
- **BREAKING** The `soda` extra of `di-effect-data` and its data-quality integration are removed: the only
  release line of its distribution pins a 2023 `distributed` with a known advisory and cannot be installed
  with the product's Dask.
- **BREAKING** The `docs` extra of `di-effect-core` is removed, and `di-effect-core[all]` no longer installs
  Sphinx. The hosted documentation site and its build are removed; documents are read as Markdown.
- The product CLI is built on Cyclopts and no longer depends on repository tooling, Typer or Click; resource
  packs are served by `di-effect-cli`. Help text changes with the framework.
- The repository's own lane, proof, policy, document, OpenSpec, pipeline and agent machinery is removed. ETHOS
  owns admission, audit, proof, pipeline projection, landing and publication; the official `spec-driven`
  schema owns Change artifacts.
- One toolchain owner and one Python lock: mise with the verbs `bootstrap`, `check` and `fix`, a uv workspace
  with a root lock, and Nox sessions for the interpreter matrix and service-backed tests. Pixi, tox, the
  justfile, the pre-commit suites and the requirement locks are removed.
- Coverage is judged against one floor of 95 over the kept sources.
- The governance capabilities are removed; product behaviour they stated is restated in product capabilities.
- The seven sibling Changes, whose subject this Change removes, are withdrawn.

Out of scope: new product features; a compatibility package or alias for anything removed; folding
`di-effect-governance` into `di-effect-data`; support for native-code dependencies, which no package here has.

## Capabilities

### New Capabilities

- `core-runtime`: runtime behaviour of the `di-effect-core` container that its consumers rely on: registry
  versions and the scopes that hold them, disposal of scoped resources, bounded asynchronous gathering, the
  optional validation and persistent-map backends.

### Modified Capabilities

- `data-platform`: requirements on transition packs, contract records and repository commands are removed;
  the data semantics are restated without them.
- `ir-governance`: the digest requirement states what the Python implementation does; requirements on
  repository contract records are removed.
- `layer-direction`: import direction follows declared import contracts; tooling exports are removed.
- `package-isolation`: packages install independently, share one version source and declare the supported
  Python range; repository package checks are removed.
- `pipeline-ir`: changed-scope proof selection is removed; two requirements are restated.
- Removed with every requirement, because each specifies the repository's own governance, which this Change
  removes or which ETHOS owns: `agent-surface-contracts`, `agent-telemetry`, `architecture-modeling`,
  `change-lifecycle`, `control-plane-coordination`, `defaults-governance`, `document-lifecycle`,
  `evidence-thresholds`, `kernel`, `mcp-bridge-contracts`, `mcp-configuration-governance`,
  `official-surface-reuse`, `openspec-validation`, `output-governance`, `proof-baseline`,
  `proof-lane-execution`, `provider-boundaries`, `repo-ontology-governance`, `runtime-boundary-loading`,
  `runtime-readiness`, `schedule-maintenance`, `taxonomy-governance`.

## Impact

- Published surface: fourteen distributions become nine; release 0.5.0 carries the removals and its
  changelog lists each removed distribution and command group.
- Contributors and agents: `mise run bootstrap`, `check` and `fix`, `uv run nox`, and the ETHOS commands
  replace the `di-effect repo`, `policy`, `docs`, `control-plane` and `workspace` commands, the justfile and tox.
- Pipelines: both Forge files are generated from one model; hosted job names change, so required checks on
  protected branches change with them.
- Records: decision records keep their content in the ETHOS record form; documents that describe removed
  machinery are removed, and Git keeps them.
- Unchanged: Python 3.12-3.14, the 500 effective-line ceiling, signed commits and hosted acceptance.
