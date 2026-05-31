# Proposal: gitlab-governance-surface-verification

## Why

The repository already governs local root project surfaces and GitLab branch-policy projections, but
the active check only validates tracked policy and the contributor-facing Markdown block. It does
not classify live GitLab API evidence for project metadata, branch protection, license detection, or
commit signature status.

That leaves provider-facing labels such as `Unverified` ambiguous: a maintainer has to guess whether
the source is project metadata, branch protection, commit signature verification, or license
detection. The late failure is not caught at commit time because no checker consumes the relevant
remote observation facts.

## What Changes

- Extend the tracked GitLab governance contract with project-surface and remote-observation
  semantics.
- Add an optional read-only observation checker path to the existing GitLab governance command so
  retained GitLab API payloads can be validated without making CI depend on provider availability.
- Refine branch-protection wording to distinguish ordinary developer direct push from maintainer
  closeout or break-glass push authority.
- Add focused tests for project metadata, license detection, commit signature, and protected-branch
  observation failures.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=gitlab-project-governance-surface; reuse=extend; change=remote
  GitLab project-surface evidence becomes classifiable and checkable.

## Non-Goals

- Mutating GitLab project settings or branch protection through repository code.
- Adding a new skill, provider authority, or GitLab-specific repository truth layer.
- Requiring hosted GitLab API access for ordinary offline policy or CI runs.
