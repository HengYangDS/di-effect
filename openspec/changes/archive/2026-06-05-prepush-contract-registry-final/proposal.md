# Proposal: Pre-push Document Contract Regression Fix

---

## Why

The local pre-push changed-test gate failed before publication because two document-governance
expectations drifted:

- `examples/README.md` no longer matched its declared root README heading contract.
- A registry completeness test still encoded the retired `entries` key as if it were the current
  registry source, while the runtime now reads current `documents` entries.

## What Changes

In scope:

- Align `examples/README.md` headings with the declared examples root contract.
- Update the registry completeness regression test to treat `entries` as retired input that is not
  scanned by the current completeness checker.
- Add the document-lifecycle spec coverage for these two governance boundaries.

Out of scope:

- Changing the root README contract itself.
- Restoring the retired registry `entries` authority.
- Reworking DocOS registry generation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=root-document-contract-and-registry-current-key; reuse=extend;
  change=Root guidance docs must satisfy declared heading contracts, and registry completeness
  checks must inspect current `documents` entries without reviving retired `entries` input;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `examples/README.md`
- `tests/unit/di_effect_tooling/repo/docs/governance/registry/test_completeness.py`
- `openspec/specs/document-lifecycle/spec.md`
