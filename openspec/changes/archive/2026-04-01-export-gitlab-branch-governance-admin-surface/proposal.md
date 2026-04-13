# Proposal: Export GitLab branch-governance admin surface

______________________________________________________________________

## Why

The tracked GitLab branch-governance contract now exists locally, and contributor docs mirror its
admin baseline. That still leaves one manual gap: operators who need to configure or audit GitLab
branch protections must copy policy intent out of prose instead of deriving it from one local
export surface.

______________________________________________________________________

## What Changes

In scope:

- add one local-first export surface for the tracked GitLab branch-governance contract
- emit both Markdown and machine-readable JSON from the same contract state
- surface the export command in contributor guidance so operator workflows stay local-first

Out of scope:

- calling GitLab APIs or mutating hosted branch protections
- changing the branch lifecycle or the already-landed governance contract itself
- introducing a second hand-maintained admin checklist outside the tracked contract

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=the tracked GitLab branch-governance contract MUST expose a
  local-first admin export surface that emits semantically aligned Markdown and JSON for operator
  configuration or audit workflows; facet:lifecycle=review,release; facet:surface=policy,docs,tool

______________________________________________________________________

## Impact

- Capability: `control-plane-coordination`
- Code: `packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_branch_governance_policy.py`
- Code: `scripts/generate/export_gitlab_branch_governance_admin.py`
- Tests: policy + export generator coverage
- Docs: `docs/onboarding/contributing.md`
