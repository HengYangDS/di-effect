# Proposal: Automate Decision Record Governance

## Why

The first decision-record repair made ADR and DEC semantically coherent, but several surfaces still
depend on human synchronization:

- ADR/DEC README tables are authored by hand even though primary records already contain the source
  metadata.
- ADR/DEC dependency maps are hand-maintained and can drift from record references and supersession
  edges.
- Implementation-link rows bind paths but do not explain the decision impact of those paths.
- ADR frontmatter still uses the older generic document header while DEC frontmatter carries
  decision-specific metadata.
- Decision updates still require manual edits across body metadata, ledgers, frontmatter, maps,
  implementation-link registries, and generated artifacts.
- Single-writer isolation correctly blocks shared-checkout risk, but its diagnostics do not separate
  the current session, stale sessions, and other active sessions with enough precision to prevent
  unsafe process termination as an operator reflex.

## What Changes

- Add one decision-artifact sync/check runtime for ADR and DEC README tables and dependency maps.
- Add implementation-link impact text as a checked authored column.
- Promote ADR frontmatter to the same decision-specific schema used by DEC.
- Add one decision update CLI that updates the selected record and refreshes derived ADR/DEC
  artifacts.
- Refine single-writer diagnostics so operators get safe action guidance without treating process
  termination as the normal remediation path.
- Wire the new checks into policy and tests.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-automation; reuse=extend; change=ADR/DEC primary
  record frontmatter, derived README/dependency map artifacts, implementation-link impact semantics,
  and decision update CLI; facet:lifecycle=authoring,validation; facet:surface=docs,cli;
  facet:consumer=human,agent,hybrid
- `proof-lane-execution`: subject=worktree-single-writer-remediation; reuse=extend; change=single
  writer diagnostics classify current, stale, and other active local agent sessions and prefer
  worktree/session migration guidance over process termination; facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:consumer=human,agent

## Out Of Scope

- Publishing a remote `submit/*` branch.
- Rewriting historical archived OpenSpec proposals.
- Changing the core single-writer invariant that one checkout should have one active local writer.
