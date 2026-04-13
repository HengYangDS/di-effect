# Design: Refine OpenSpec Capability Registry And Runtime Proof

______________________________________________________________________

## Context

The repository already moved away from legacy `active/` and `archive/` trees under `openspec/specs/`, and it already treats direct live capability paths as the normative owner. That fixed the largest layout problem, but it did not yet make future routing decisions executable enough.

The remaining ambiguity has three roots:

1. The capability registry still describes a stable owner object and invariant, but it does not yet publish boundary distinctions strong enough to explain why a neighboring capability is different.

1. Several live specs still leak backend-neutral agent concerns across the wrong owners, so the taxonomy is not yet clean even if the registry improves.

1. The retained OpenSpec drill proves CLI and repo-local validation layers, but it still underuses official schema and template surfaces, and the current MCP smoke path for `openspec` only exercises bridge-status metadata rather than an actual MCP tool call that runs the official `openspec` surface.

1. Historical routing evidence still conflates three different situations:

   - archived entries that can be normalized cleanly,
   - archived entries that are genuinely ambiguous under the new taxonomy,
   - and archived facet metadata that uses obsolete axes or values.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make capability routing criteria explicit enough to stay MECE under dynamic scenarios without creating a second normative owner layer.
- Eliminate the current overlap around backend-neutral activation and shared skill interfaces.
- Eliminate the remaining leak between backend-neutral agent defaults, control-plane state, provider boundaries, and proof gates.
- Keep dynamic routing axes orthogonal so semantic surface, execution packaging, and authority do not collapse into one another.
- Add a separate archived-history interpretation layer so historical route cleanup and
  historical facet cleanup do not contaminate live capability ownership.
- Reuse more of the official OpenSpec surface so repo-local scaffolding proves itself against official schema and template resolution rather than only against local checks.
- Reuse existing MCP smoke, bridge-status, and runtime-contract checks inside the retained OpenSpec full-chain drill.
- Keep the model portable across agent backends and reusable across projects.

**Non-Goals:**

- Replace official OpenSpec CLI lifecycle semantics.
- Recreate vendor-specific wrapper roots such as `.codex/` or another backend-named root as tracked truth.
- Claim support for remote MCP transport when the repository only provides a local stdio bridge.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec schema which <name>`
  - `openspec schema validate <name>`
  - `openspec templates --schema <name> --json`
  - `openspec validate --changes`
  - `openspec validate --specs`
  - `openspec archive <slug>`
  - `openspec show --json`

- Repo-local extensions retained:

  - capability registry, orthogonal facet policy, and taxonomy projection checks
  - direct-capability routing validation and historical alias normalization
  - archive closeout wrapper and legacy cleanup
  - retained drill composition and evidence formatting
  - MCP runtime override that chooses the meaningful smoke probe for the local `openspec` server

- Rejected parallel workflow:

  - a repo-local replacement for OpenSpec lifecycle or a second capability-owner registry was rejected because it would duplicate authority and drift from the official tool.

______________________________________________________________________

## Decisions

- Keep live truth at `openspec/specs/<capability>/spec.md` only.
  Rationale: official OpenSpec already uses direct capability paths; the registry must remain additive metadata, not a second normative owner.

- Extend the capability registry with decision axes and adjacent boundary capabilities.
  Rationale: `owner_object + primary_invariant` identifies the stable owner, but MECE also depends on knowing which neighboring capabilities frequently look similar and which dynamic axes matter when the same owner is expressed across CLI, MCP, docs, skills, or runtime packaging.

- Strengthen adjacent boundaries into explicit boundary distinctions.
  Rationale: a flat neighbor list is not enough. Maintainers need a short, validated rule explaining when to route to the neighbor instead. Reciprocal boundary rules make the model much harder to drift back into overlap.

- Separate historical interpretation from live routing.
  Rationale: archived changes are evidence, not current truth. A tracked history-normalization
  policy can normalize known legacy routes and classify genuinely ambiguous or demo-only history
  without rewriting proposals or weakening active routing rules.

- Use orthogonal dynamic axes.
  Rationale: the previous facet model mixed semantic surfaces with execution packaging. `surface=docker` and `mode=container` overlap, so the model was not actually MECE. The corrected model separates:

  - `lifecycle`: where change pressure occurs
  - `surface`: semantic surface such as `cli`, `mcp`, `skills`, `docs`, `schema`
  - `execution`: where the relevant execution runs (`host`, `container`)
  - `authority`: which layer is authoritative (`official`, `repo-local`, `derived`)
  - `consumer`: who primarily consumes the behavior (`human`, `agent`, `hybrid`)

- Add `agent-surface-contracts` as a new live capability.
  Rationale: backend-neutral root activation, shared OpenSpec workflow skills, neutral skill interface contracts, and neutral agent defaults are still structurally coupled and do not belong to official lifecycle authority, provider boundaries, MCP bridge semantics, control-plane state, or proof thresholds.

- Narrow neighboring capabilities to one real invariant each.
  Rationale: `official-surface-reuse` owns official-vs-local lifecycle authority plus official schema/template reuse, `provider-boundaries` owns provider adapter isolation, `agent-surface-contracts` owns backend-neutral repository agent surfaces and defaults, `control-plane-coordination` owns shared state isolation and mastership, `mcp-bridge-contracts` owns CLI-backed MCP behavior, and `proof-baseline` owns proof thresholds only.

- Treat facet-only variation as non-promotional by default.
  Rationale: a new capability is justified only when the owner object, primary invariant, or authoritative semantic layer changes. Variation that only changes lifecycle, surface, execution, consumer, or authority values remains within the existing capability plus facets.

- Normalize archived facet drift explicitly.
  Rationale: historical reports should not count obsolete encodings such as `surface=docker`
  or `mode=local` as if they were valid current coverage. Known drift can be translated through
  tracked rules; unknown drift must stay visible and excluded from valid facet coverage.

- Publish topology health as review evidence rather than as automation.
  Rationale: static MECE rules are not enough. Maintainers also need derived signals showing
  no-history capabilities, active-only capabilities, and history-normalization-heavy capabilities.
  Those signals sharpen split or merge review without pretending route counts can rewrite the
  taxonomy automatically.

- MCP smoke must execute a real `openspec` MCP tool call.
  Rationale: `spec_bridge_status` is useful readiness metadata, but it is not proof that the service can actually execute the official `openspec` tool surface. The retained drill should keep bridge-status evidence, but the smoke lane must prove a real tool invocation through the MCP server.

- Reuse official OpenSpec schema and template surfaces inside the retained drill.
  Rationale: if the repository claims that `openspec/config.yaml` and `openspec/schemas/di-effect-spec-driven/` are additive extensions, the retained drill should prove that the official CLI can resolve, validate, and materialize that schema and its templates.

- Docker remains a runtime-packaging surface, not a remote MCP transport claim.
  Rationale: the repository packages OpenSpec runtime and health checks inside Docker, but it still exposes the `openspec` MCP bridge as a local stdio server. Docker proof should stay explicit runtime proof, not implied transport support.

______________________________________________________________________

## Risks / Trade-offs

- More registry metadata increases validation pressure.
  Mitigation: keep the registry additive, machine-validated, and rendered into published taxonomy views so drift is visible.
- Reciprocal boundary rules add maintenance cost when topology changes.
  Mitigation: that cost is desirable because topology changes are exactly where hidden overlap re-enters. Failing fast is cheaper than letting ambiguous ownership spread.
- Stronger facet orthogonality may require updating examples and habits.
  Mitigation: keep facet metadata optional for backward compatibility while validating new active changes against the corrected axis model.
- A real MCP tool invocation can fail for more reasons than bridge-status metadata.
  Mitigation: retain both readiness snapshot and smoke output so failures remain diagnosable rather than opaque.
- Historical normalization can be mistaken for live routing authority.
  Mitigation: keep the policy in a separate tracked file, use it only for archived entries, and
  report normalization explicitly in routing evidence.

______________________________________________________________________

## Migration Plan

- Finalize the active change artifacts around decision axes, explicit boundary distinctions, official schema/template proof reuse, and real MCP proof.
- Extend the capability registry, facet policy, validation helpers, and taxonomy projection code.
- Add the archived-history normalization policy plus routing and facet interpretation helpers.
- Override the repository `openspec` smoke probe so MCP smoke executes a real `openspec` tool call.
- Extend the retained drill with official schema resolution, schema validation, and template materialization checks.
- Update the drill, routing reports, live specs, docs, and tests to use the refined model,
  including topology-health review signals and explicit archived-history classifications.
- Archive the change after live specs and generated projections are synchronized.

______________________________________________________________________

## Open Questions

- Should a future environment-specific drill start the containerized runtime and exercise `openspec` inside Docker, or is the default portable contract better kept as host-side MCP invocation plus explicit runtime packaging proof?
