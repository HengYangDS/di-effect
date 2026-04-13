# Proposal: Refine OpenSpec Capability Registry And Runtime Proof

______________________________________________________________________

## Why

The repository already fixed the largest OpenSpec layout mistakes: live capability truth now belongs under the capability spec surface at [openspec/specs/](../../../specs), and active-vs-archive state belongs under [openspec/changes/](../../). That was necessary, but it was not sufficient.

Three structural gaps remain.

First, the capability registry still leaves too much routing judgment implicit. It records a stable owner object and invariant, but it does not yet publish boundary distinctions strong enough to explain why a neighboring capability is different, and it does not yet declare which dynamic decision axes matter for each capability. That means the taxonomy is cleaner than the legacy grouped model, but it is still not strong enough to stay MECE under dynamic scenarios.

Second, several live capabilities still leak backend-neutral agent concerns across the wrong owners. Root activation, shared workflow skills, canonical skill interfaces, neutral agent defaults, multi-agent shared-state isolation, provider boundaries, and proof gates are still not fully separated by invariant.

Third, the retained proof chain still under-proves the official surface model. MCP proof was previously helper-only, and the drill still does not reuse enough official OpenSpec schema and template surfaces to prove that repo-local workflow scaffolding remains anchored on the official tool instead of ad hoc local logic.

Fourth, the dynamic evidence loop is still incomplete. Archived history still mixes true
legacy ambiguity, demo-only capability labels, and outdated facet encodings such as
execution expressed through `surface` or `mode`. Without an explicit historical
interpretation layer, routing signals can overstate certainty or count invalid historical
facet metadata as if it were valid current coverage.

______________________________________________________________________

## What Changes

In scope:

- Strengthen the machine-readable capability registry so each live capability records family, owner object, primary invariant, routing question, decision axes, explicit boundary-distinction rules, recommended facets, and historical aliases without creating a second normative owner layer.
- Make capability boundaries executable under dynamic scenarios by validating reciprocal boundary distinctions and by codifying that facet-only variation does not justify a new capability.
- Materialize `agent-surface-contracts` as the single live owner for backend-neutral root activation, shared OpenSpec workflow skills, neutral `skills/<skill>/agents/interface.yaml` contracts, and backend-neutral agent defaults.
- Redefine the dynamic facet registry so semantic surface, execution packaging, authority layer, lifecycle stage, and consumer remain orthogonal. In particular, Docker or container execution MUST stop masquerading as a semantic surface.
- Add a tracked archived-history normalization policy for legacy capability labels, legacy
  `via=` tokens, and outdated facet encodings so routing evidence can improve without
  rewriting archives or weakening active routing rules.
- Extend routing-signal evidence with topology-health review signals that distinguish direct
  history, historical normalization, ambiguous legacy buckets, out-of-taxonomy demo routes,
  invalid archived facets, and capabilities with no or only-active history.
- Narrow overlapping live capabilities so `official-surface-reuse`, `provider-boundaries`, `control-plane-coordination`, `proof-baseline`, and `mcp-bridge-contracts` each keep only their real invariant.
- Strengthen the retained OpenSpec full-chain drill so MCP proof reuses an actual `openspec` MCP tool invocation, keeps bridge-status evidence separate, and also reuses official schema and template surfaces to prove repo-local scaffolding stays additive.
- Update taxonomy projections, routing signals, validation, docs, and tests to use the richer registry and orthogonal facet model.

Out of scope:

- Reintroduce a second normative owner layer under `openspec/specs/`.
- Replace official OpenSpec lifecycle semantics with a repo-local dialect.
- Claim remote MCP transport support when the repository only provides a local stdio bridge.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: change=materialize the backend-neutral repository agent surface owner and move leaked activation, workflow-skill, interface, and neutral-default requirements into it; facet:lifecycle=activation,authoring,runtime; facet:surface=skills,docs,schema; facet:authority=repo-local
- `taxonomy-governance`: change=make capability boundaries explicit through decision axes, boundary-distinction rules, reciprocal adjacency validation, historical interpretation rules, topology-health review signals, and the global rule that facet-only variation does not justify a new capability; facet:lifecycle=authoring,validation; facet:surface=schema,docs; facet:authority=repo-local
- `openspec-validation`: change=validate registry boundary rules, reciprocal adjacency, decision axes, orthogonal dynamic facet policy, tracked archived-history normalization, and topology-health routing evidence together with live taxonomy projections; facet:lifecycle=validation,authoring; facet:surface=schema,docs,cli; facet:authority=repo-local
- `official-surface-reuse`: change=narrow scope to official CLI authority, official schema/template reuse, and additive repo-local lifecycle extensions only; facet:surface=cli,docs; facet:authority=official,repo-local
- `mcp-bridge-contracts`: change=keep bridge ownership on CLI-backed MCP behavior and require proof through an actual `openspec` MCP tool call rather than readiness metadata alone; facet:lifecycle=runtime,validation; facet:surface=mcp,cli; facet:execution=host,container; facet:authority=official,repo-local
- `provider-boundaries`: change=keep provider adapter isolation separate from neutral agent-surface ownership; facet:surface=docs,schema; facet:authority=repo-local
- `control-plane-coordination`: change=own multi-agent shared-state isolation while moving neutral agent defaults back to the backend-neutral agent surface; facet:lifecycle=implementation,runtime; facet:surface=docs,schema; facet:consumer=agent,hybrid; facet:authority=repo-local
- `proof-baseline`: change=remove backend-neutral workflow guidance and coordination-state requirements so proof baseline remains proof-threshold-only; facet:lifecycle=validation; facet:surface=cli,docs,schema; facet:authority=repo-local
- `proof-lane-execution`: change=run one retained drill across official CLI validation, official schema/template proof, actual MCP service invocation, bridge-status capture, and runtime contract reuse; facet:lifecycle=runtime,validation; facet:surface=cli,mcp,docs; facet:execution=host,container; facet:authority=official,repo-local
- `evidence-thresholds`: change=retain official schema/template evidence, MCP invocation evidence, bridge-status evidence, and runtime-contract evidence under the canonical OpenSpec artifact root; facet:lifecycle=runtime,validation; facet:surface=mcp,cli,docs; facet:execution=host,container; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/openspec_capability_registry.toml](../../../../.config/tooling/repo/openspec_capability_registry.toml)
  - [.config/tooling/repo/openspec_dynamic_facets.toml](../../../../.config/tooling/repo/openspec_dynamic_facets.toml)
  - [.config/tooling/repo/openspec_history_normalization.toml](../../../../.config/tooling/repo/openspec_history_normalization.toml)
  - [.config/tooling/mcp/runtime.toml](../../../../.config/tooling/mcp/runtime.toml)
  - [openspec/specs/README.md](../../../specs/README.md)
  - [openspec/specs/\*/spec.md](../../../specs)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec\_\*.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [scripts/checks/check_openspec\_\*.py](../../../../scripts/checks)
  - [scripts/maintenance/generate_openspec_routing_signals.py](../../../../scripts/maintenance/generate_openspec_routing_signals.py)
  - [scripts/maintenance/update_openspec_taxonomy_overview.py](../../../../scripts/maintenance/update_openspec_taxonomy_overview.py)
  - [scripts/run/run_openspec_full_chain_drill.py](../../../../scripts/run/run_openspec_full_chain_drill.py)
  - [tools/mcp/README.md](../../../../tools/mcp/README.md)
  - [tools/agentic/README.md](../../../../tools/agentic/README.md)
  - [skills/README.md](../../../../skills/README.md)
  - [docs/guides/reference/spec-workflow.md](../../../../docs/guides/reference/spec-workflow.md)
  - [tests/unit/di_effect_tooling/test_openspec\_\*.py](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/test\_*openspec*.py](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - Live capability routing metadata becomes stricter and more explicit at boundaries.
  - Capability boundaries will now fail validation if one side declares an adjacent boundary without a reciprocal distinction on the other side.
  - Dynamic facet metadata becomes more orthogonal, so older noncanonical axis choices must not be reintroduced in active changes.
  - The retained drill will now fail if the `openspec` MCP server can report readiness but cannot execute the official `openspec` tool surface through the bridge.
  - The retained drill will also fail if the project-local OpenSpec schema or resolved templates drift from the official OpenSpec schema surfaces they claim to reuse.
