# Proposal: Remote Docs Mdformat Spec Drift

---

## Why

GitLab `dev` pipeline 2340 failed in both `docs` and `policy` because the hosted docs format gate
found three live OpenSpec spec files that were not in canonical markdown format:

- `openspec/specs/control-plane-coordination/spec.md`
- `openspec/specs/openspec-validation/spec.md`
- `openspec/specs/taxonomy-governance/spec.md`

Local pre-push had used cache hits for the relevant markdown-format lane and did not recheck those
full-scope files before publication.

## What Changes

In scope:

- Reformat the three live OpenSpec spec files with `di-effect docs format markdown`.
- Record the hosted docs mdformat failure as a document-lifecycle closeout.

Out of scope:

- Changing OpenSpec requirement semantics in the three formatted specs.
- Reworking pre-push cache policy in this repair commit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=hosted-docs-mdformat; reuse=extend; change=hosted docs format
  failures on live specs must be closed with the canonical docs formatter;
  facet:lifecycle=validation; facet:surface=docs

## Impact

- Affected docs:

  - `openspec/specs/control-plane-coordination/spec.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Validation:

  - `di-effect docs check fast` on the affected specs.
  - OpenSpec strict validation and spec-delta checks.
  - Fast-cached policy.
