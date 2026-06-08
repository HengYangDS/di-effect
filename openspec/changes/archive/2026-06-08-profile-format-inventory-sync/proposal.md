# Proposal: profile-format-inventory-sync

## Why

The full `kernel-convergence-closure` profile exposed two tracked proof projection drifts after the
retired-term cleanup closeout:

- the rendered quality-tooling inventory counts were out of date;
- a live OpenSpec spec still needed repository Markdown formatter normalization under the full
  profile.

Both are publication blockers and should be resolved as tracked task-worktree changes rather than
left as generated drift in the primary coordination checkout.

---

## What Changes

- Regenerate the tracked quality tooling inventory projection.
- Normalize the affected live OpenSpec spec through `di-effect docs format markdown`.
- Normalize archived OpenSpec proposal formatter drift surfaced by the strict profile.
- Remove stale mypy suppression residue surfaced by the full profile.
- Refresh repo-local MCP client projections surfaced by the full profile.
- Normalize kernel and proof-lane live spec formatter drift surfaced after rebasing onto current
  `dev`.
- Repair import-style module namespace bindings surfaced after rebasing onto current `dev`.
- Refresh DocOS generated catalog projection surfaced by the full profile.
- Repair test JSON boundary parsing surfaced by the full profile.
- Normalize examples and archived OpenSpec Markdown formatter drift surfaced by the strict profile.
- Normalize OpenSpec change guide Markdown formatter drift surfaced after rebasing onto current
  `dev`.
- Repair duplicate DocOS guide ID residue surfaced by registry validation and refresh the registry
  guide projection.
- Rename unstable validation blueprint path residue surfaced by semantic naming and refresh DocOS
  path projections.
- Normalize latest `dev` DocOS and planning Markdown formatter drift surfaced by full profile.
- Normalize latest `dev` runtime-readiness and taxonomy-governance live spec formatter drift with
  matching OpenSpec deltas.
- Normalize latest `dev` package-isolation live spec formatter drift with a matching OpenSpec delta.
- Remove stale `cli.runtime_support` import residue surfaced by the agent-harness gate.
- Refresh the CLI help contract lock for the agent-harness trigger applicability command.
- Record proof-baseline coverage that full closure profile projection drift is repaired through the
  repository generator/formatter before closeout.
- Record repo-ontology coverage that its live specification remains formatter-stable under full
  closure profile runs.
- Normalize latest `dev` provider-boundaries live spec formatter drift with a matching OpenSpec
  delta.
- Normalize latest `dev` change-lifecycle live spec formatter drift surfaced by full profile.
- Normalize latest `dev` proof-lane-execution live spec formatter drift surfaced by full profile.
- Normalize strict markdownlint link-label and line-length drift across active docs, examples, and
  archived OpenSpec evidence surfaced by full profile.
- Reduce `ruff-advisory` budget overflow by removing boolean-position advisory residue in tooling
  CLI helpers without changing command semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=profile-format-inventory-sync; reuse=extend; change=full closure profile
  projection, strict markdownlint, and strict advisory-budget drift are repaired through canonical
  generators, formatters, and direct helper cleanup before task closeout;
  facet:lifecycle=validation; facet:surface=generated-docs, openspec, docs, python;
  facet:authority=repo-local
- `repo-ontology-governance`: subject=profile-format-inventory-sync; reuse=extend; change=repo
  ontology specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local
- `kernel`: subject=profile-format-inventory-sync; reuse=extend; change=kernel specifications remain
  formatter-stable under full closure profile runs; facet:lifecycle=validation;
  facet:surface=openspec; facet:authority=repo-local
- `proof-lane-execution`: subject=profile-format-inventory-sync; reuse=extend; change=proof-lane
  specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local
- `runtime-readiness`: subject=profile-format-inventory-sync; reuse=extend; change=runtime-readiness
  specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local
- `taxonomy-governance`: subject=profile-format-inventory-sync; reuse=extend;
  change=taxonomy-governance specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local
- `package-isolation`: subject=profile-format-inventory-sync; reuse=extend; change=package-isolation
  specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local
- `provider-boundaries`: subject=profile-format-inventory-sync; reuse=extend;
  change=provider-boundary specifications remain formatter-stable under full closure profile runs;
  facet:lifecycle=validation; facet:surface=openspec; facet:authority=repo-local

---

## Non-Goals

- Changing quality inventory coverage semantics.
- Changing Markdown formatting rules.
- Changing example catalog selection behavior.
- Changing MCP runtime configuration semantics.
- Changing import-style policy semantics.
- Changing DocOS registry semantics.
- Changing notebook catalog validation semantics.
- Changing examples or archived OpenSpec requirement semantics while normalizing Markdown.
- Changing DocOS registry semantics beyond assigning a unique guide ID.
- Changing validation blueprint workflow semantics while renaming the unstable path.
- Changing agent-harness trigger applicability semantics.
- Changing CLI help text semantics beyond generated lock synchronization.
- Changing provider boundary semantics while normalizing Markdown.
- Changing change-lifecycle semantics while normalizing Markdown.
- Changing command semantics while reducing strict advisory budget.
- Editing unrelated task worktrees or review-state branches.
