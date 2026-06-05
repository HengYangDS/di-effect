# Proposal: Hypothesis Root Artifact Guard

---

## Why

Pre-push full policy failed after changed tests because Hypothesis wrote `.hypothesis/constants` in
the repository root. The existing test-runner environment already sets
`HYPOTHESIS_STORAGE_DIRECTORY`, but Python startup does not reliably auto-import the repo-root
`sitecustomize.py` before command-plane imports or direct repo Python probes can import Hypothesis.

The public `./di-effect` launcher is the earliest shared command-plane boundary for local proof
runs, pre-push, and changed-test delegation. It must bind Hypothesis storage before any Python
import-readiness probe can create root artifacts.

## What Changes

In scope:

- Export `HYPOTHESIS_STORAGE_DIRECTORY=${DI_EFFECT_REPO_ROOT}/var/cache/hypothesis` from the public
  `./di-effect` launcher before Python import probes run.
- Preserve explicit custom Hypothesis storage paths.
- Continue overriding missing or default `.hypothesis` storage paths.
- Validate the launcher behavior with a real Hypothesis storage probe and root artifact policy.

Out of scope:

- Allowing `.hypothesis` as a root artifact.
- Moving Hypothesis cache state outside `var/`.
- Changing property-test semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hypothesis-root-artifact-storage; reuse=extend; change=The public
  proof launcher binds Hypothesis storage under `var/cache/hypothesis` before Python import probes
  can create `.hypothesis` in the repo root; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

## Impact

- `di-effect`
