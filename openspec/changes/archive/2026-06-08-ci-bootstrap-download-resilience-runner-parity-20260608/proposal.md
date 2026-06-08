# Proposal: CI Bootstrap Download Resilience And Runner Parity

---

## Why

Hosted CI closeout showed that repository logic was clean while dependency and release-asset
downloads from external mirrors were slow enough to dominate proof time. Existing helpers already
centralize downloads and retries, but the external download helper discarded partial payloads
between attempts and had no low-speed guard. That leaves large GitHub release assets and package
archives more likely to restart from zero after a transient network break.

This is not a feature change. It is a proof-lane resilience change: make external download behavior
bounded, resumable, and testable so runner slowness is classified as runtime evidence rather than
manual chat diagnosis.

## What Changes

- Extend the shared CI download helper with resumable partial downloads, a bounded low-speed guard,
  and a longer default total download window.
- Keep all hosted and emulator release-asset fetches routed through the existing shared helper.
- Add focused tests for the new helper contract.
- Update proof-lane OpenSpec and CI README text so the behavior is durable policy, not an incidental
  shell detail.

## Non-Goals

- No runner infrastructure mutation in this batch.
- No mirror replacement.
- No new CI bootstrap wrapper or second download authority.
- No change to Python runtime floor or portability lane semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ci-bootstrap-download-resilience; reuse=extend; change=hosted and
  emulator external downloads use one repo-owned helper that retries, preserves partial payloads
  between attempts, enforces bounded timeout and low-speed controls, and stages successful payloads
  before extraction; facet:lifecycle=runtime; facet:surface=cli; facet:authority=repo-local

## Impact

- `.config/ci/scripts/download_file.sh`
- `.config/ci/README.md`
- `tests/unit/di_effect_tooling/repo/ci/test_bootstrap_download_resilience.py`
- `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
- `openspec/specs/proof-lane-execution/spec.md`
