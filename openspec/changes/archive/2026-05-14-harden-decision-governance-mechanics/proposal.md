# Proposal: Harden decision governance mechanics

---

## Why

ADR and DEC now share generated indexes, manifests, dependency maps, and quality gates, but several
mechanics still allowed drift or local residue to escape review:

- Decision schema files were only checked for presence, not used to validate the registry and
  generated manifest or review-report payloads.
- Decision review reports could run without leaving complete machine-readable evidence for later
  review.
- Task closeout counted every active OpenSpec change present in a worktree, including primary-owned
  changes unrelated to the task branch.
- Official task-worktree retirement guidance still named stash as a cleanup path, while repository
  residue policy did not detect existing stash entries.
- Repo-local MCP target discovery was coupled to payload rendering, which made post-create and
  closeout checks pay for configuration rendering when they only needed target paths.

## What Changes

In scope:

- Validate ADR/DEC family registry, generated decision manifest, and review-report payloads against
  tracked schema contracts.
- Persist staleness, drift radar, and spot-check JSON evidence in the policy docs slice.
- Project the decision-family registry contract fields into the generated manifest so ADR and DEC
  expose the same family mechanics to machine consumers.
- Make task closeout active-change review scope-aware by using task-branch changes relative to the
  branch merge-base.
- Treat git stash entries as repository residue and remove stash from task-retirement guidance.
- Expose render-free repo-local MCP config target path discovery for post-create and closeout flows.

Out of scope:

- Reworking ADR/DEC primary record semantics.
- Publishing task or integration branches remotely.
- Cleaning unrelated local worktrees or task branches owned by other agents.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-governance-machine-contracts; reuse=extend; change=decision
  artifact validation enforces tracked ADR/DEC registry, manifest, and review-report schemas,
  persists review evidence, and projects registry family mechanics into the manifest;
  facet:lifecycle=validation; facet:surface=docs,schema
- `change-lifecycle`: subject=task-closeout-residue-scope; reuse=extend; change=task closeout active
  OpenSpec review is branch-scope aware and stash entries are reported as residue;
  facet:lifecycle=archive; facet:surface=cli
- `mcp-configuration-governance`: subject=repo-local-mcp-target-discovery; reuse=extend;
  change=repo-local MCP target paths can be discovered without rendering MCP payloads;
  facet:lifecycle=runtime; facet:surface=mcp
