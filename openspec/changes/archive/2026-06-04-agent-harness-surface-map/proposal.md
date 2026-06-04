# Proposal: agent-harness-surface-map

---

## Why

The agent-harness discussion exposed a real classification gap. A narrow implementation can improve
one projection, but it can still miss the broader harness surface: OpenSpec, tracked skills, MCP,
control-plane runtime, task worktrees, proof lanes, Chronicle, active directives, and stable
machine-readable manifests all shape agent behavior.

Tao already provides the judgment chain. The missing repository artifact is a bounded map that says
which harness surfaces occupy which Tao layer, what each surface owns, and what each surface must
not claim.

---

## What Changes

In scope:

- Add a machine-readable agent harness surface map under `docs/_meta`.
- Add a research dossier that records external references and maps repository surfaces to the Tao
  chain.
- Record conversation-coverage tests and destructive design options so broad harness claims cannot
  collapse into one local projection during closeout.
- Add OpenSpec requirements that harness analysis must cover the full surface family instead of one
  local execution slice.
- Update the research indexes so the dossier is discoverable.

Out of scope:

- Adding a new agent runtime, host plugin, MCP server, or workflow authority.
- Importing OpenSpec upstream, Spec Kit, Superpowers, or MCP as repository authority.
- Replacing the existing tracked skill layer, active directives, control plane, or Chronicle.
- Building a harness doctor CLI in this change.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-surface-map; reuse=extend; change=agent-facing
  harness analysis exposes a bounded Tao-layer surface map across OpenSpec, skills, MCP,
  control-plane, proof, Chronicle, directives, worktrees, and machine manifests;
  facet:surface=docs,schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `docs/studies/README.md`
  - `docs/studies/dossiers/README.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Adds descriptive JSON metadata for agent harness surfaces.
  - Adds non-normative research content with explicit promotion boundaries.
  - Does not change runtime behavior.
