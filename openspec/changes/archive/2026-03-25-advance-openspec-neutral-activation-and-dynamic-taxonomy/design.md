# Design: Advance OpenSpec Neutral Activation and Dynamic Taxonomy

______________________________________________________________________

## Context

The repository already follows the official OpenSpec lifecycle more closely than before:
active work lives under `openspec/changes/`, live truth lives under `openspec/specs/`,
archive closeout reuses `openspec archive`, and tracked shared workflow knowledge already
lives under `skills/` with backend-neutral machine interfaces at
`skills/<skill>/agents/interface.yaml`.

The remaining failure is conceptual rather than mechanical.

1. The current live capability model is still two-layered. The live spec path is one of
   four coarse parents (`governance`, `architecture`, `agentic`, `quality`), but actual
   ownership is delegated to `Sub-capability` metadata and boundary-doc registries. That
   means the live spec file is not the true owner; it is only a container. Under sustained
   change load this weakens MECE, raises authoring burden, and creates a repo-local shadow
   taxonomy on top of official OpenSpec.
1. Host activation is still under-specified. A local vendor directory such as `.codex/`
   can still appear more important than canonical tracked surfaces because the repository
   root does not publish one neutral activation entrypoint.
1. Dynamic context still needs a stable home. Lifecycle stage, runtime surface,
   execution mode, and consumer are real signals, but they are not normative owners.
1. The repository has reusable proof pieces (`openspec validate`, repo-local checks,
   routing reports, toolchain probe, MCP diagnostics), but still no single retained drill
   proving the OpenSpec mechanism works end-to-end.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- restore one-to-one alignment between live capability owner and live spec file;
- keep dynamic context orthogonal to ownership through optional validated facets;
- make root activation backend-neutral without replacing official OpenSpec semantics;
- distinguish CLI semantics, local stdio MCP bridge execution, and Docker runtime packaging;
- add one retained full-chain drill composed from existing validators and probes.

**Non-Goals:**

- invent a second tracked ownership registry or vendor-specific workflow root;
- keep `Sub-capability` as the real owner while pretending the parent capability is enough;
- implement a remote OpenSpec MCP transport that the repository does not actually ship;
- split capabilities by package layout, team chart, or temporary project wave.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate --changes`
  - `openspec validate --specs`
  - `openspec archive <slug>`
  - `openspec update`

- Repo-local extensions retained:

  - `openspec/config.yaml` rules and project-local schema `di-effect-spec-driven`
  - tracked `skills/openspec-*` and `skills/di-effect-openspec-workflow/`
  - `skills/<skill>/agents/interface.yaml` as backend-neutral machine contract
  - root `AGENTS.md` as a neutral host entrypoint into tracked workflow surfaces
  - repo-local dynamic facet registry and validation for optional routing context
  - `scripts.maintenance.archive_openspec_change` as a thin official-closeout wrapper
  - full-chain drill orchestration that composes existing validation, routing, and MCP diagnostics

- Rejected parallel workflow:

  - keeping coarse grouped capabilities plus a second normative sub-capability tree
  - re-centering `.codex/` or another host root as repository truth
  - treating Dockerized execution as evidence that a remote MCP transport exists

______________________________________________________________________

## Decisions

### 1. Flatten the live owner model to one capability layer

The live owner tree becomes single-layered: one live capability equals one live spec folder
under `openspec/specs/<capability>/spec.md`.

The current stable former sub-capabilities are promoted into direct live capabilities:

- `change-lifecycle`
- `taxonomy-governance`
- `official-surface-reuse`
- `defaults-governance`
- `document-lifecycle`
- `layer-direction`
- `package-isolation`
- `architecture-modeling`
- `runtime-boundary-loading`
- `control-plane-coordination`
- `provider-boundaries`
- `mcp-bridge-contracts`
- `runtime-readiness`
- `schedule-maintenance`
- `proof-baseline`
- `proof-lane-execution`
- `openspec-validation`
- `evidence-thresholds`

The former coarse buckets (`governance`, `architecture`, `agentic`, `quality`) become
navigational concern groups only. They are no longer live owners.

Rationale: this restores direct alignment between official capability semantics and the
repo-local owner model. The live spec file again becomes the real owner instead of a
parent wrapper around another registry.

### 2. Remove normative requirement-level owner metadata

Once each live capability is direct and sufficiently fine-grained, requirement blocks no
longer need a second owner line such as `- Sub-capability:`. The capability folder itself
is the owner.

Rationale: duplicate owner metadata becomes redundant and brittle once capability granularity
is correct.

### 3. Keep dynamic context in optional validated facets

Dynamic context is represented only by optional proposal metadata of the form
`facet:<axis>=<value[,value]>`. Facets are additive context, not ownership.

Initial axes remain tracked in `.config/tooling/repo/openspec_dynamic_facets.toml`.
Omission remains backward-compatible.

Rationale: MECE survives dynamic change only when owner and context are separated.

### 4. Publish one neutral root activation entrypoint

Add a tracked root `AGENTS.md` that points to the canonical tracked workflow surfaces:
`rules/agents/agents.md`, `skills/`, `docs/_meta/agent_manifest.json`,
`openspec/changes/README.md`, and `tools/mcp/README.md`.

Rationale: this makes repository activation host-neutral and makes `.codex/` removable
without losing tracked capability.

### 5. Treat CLI, stdio MCP, and Docker as distinct surfaces

- CLI remains the semantic authority.
- The `openspec` MCP server remains a thin local stdio bridge over the CLI.
- Docker packaging provides reproducible runtime for CLI or probe execution, not an implied
  remote MCP transport.

Rationale: collapsing these surfaces creates false capability claims and confuses what is
actually implemented.

### 6. Reuse existing proof primitives through one drill orchestrator

Add one OpenSpec full-chain drill command that composes:

- official `openspec validate --changes` and `openspec validate --specs`
- repo-local completeness, spec-delta, and backend-neutrality checks
- routing-signal generation
- spec toolchain probe
- MCP assembly validation and profile explanation
- native spec-bridge readiness snapshot

Rationale: the missing ability is orchestration plus retained evidence, not another framework.

______________________________________________________________________

## Risks / Trade-offs

- **Live capability migration is broad**: many paths, tests, and docs will change together.
  This is preferable to preserving a structurally weak model.
- **Archived history still contains grouped capability references**: derived routing must
  normalize legacy `via=` metadata to the new direct capability names rather than losing
  history.
- **Some capabilities become single-requirement specs at first**: that is acceptable when
  the invariant is genuinely distinct; capability count is cheaper than a false owner layer.
- **Root `AGENTS.md` can alter host behavior**: keep it thin and pointer-based.
- **The full-chain drill can reveal latent environment failures**: retain partial evidence
  instead of hiding the failure.

______________________________________________________________________

## Migration Plan

1. Rewrite the active change artifacts to describe the single-layer capability model.
1. Migrate live `openspec/specs/` current truth from grouped owners to direct capabilities.
1. Update templates, config, taxonomy overview generation, and repo-local checks to the
   direct-capability model.
1. Add neutral root activation and clarify CLI/MCP/Docker boundaries.
1. Add dynamic facet validation/reporting and one full-chain drill.
1. Run focused tests plus the full-chain drill and retain the evidence bundle.

______________________________________________________________________

## Open Questions

- Should the repository eventually archive or externally snapshot the former grouped
  capability docs as historical design evidence, or is derived routing history sufficient?
- If a future remote OpenSpec MCP transport is introduced, should it be modeled as a new
  capability or as an implementation detail of `mcp-bridge-contracts`?
