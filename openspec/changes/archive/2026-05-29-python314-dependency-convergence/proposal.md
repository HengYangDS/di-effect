# Proposal: Python 3.14 Dependency Convergence

## Why

The repository runtime contract already declares Python `>=3.12,<3.15` and
`tool.di_effect.python.max = "3.14"`, but hosted GitHub/GitLab portability lanes and local emulator
matrix workflows still enumerate only Python 3.12 and 3.13. That creates a split authority: package
metadata and tox claim Python 3.14 support while the hosted CI proof surface does not prove the
active maximum.

Dependency manifests also need to follow the same authority chain. Direct dependency floors live in
package metadata and `pyproject.toml`; generated requirements and lockfiles must move through the
existing requirements workflow instead of manual edits or a second dependency registry.

## What Changes

- Extend hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrices to include the active maximum Python version from the repository policy: 3.14.
- Add focused CI surface tests that fail when the portability matrices omit any version in the
  active support window.
- Refresh generated dependency manifests and lockfiles through the repository requirements workflow
  and `uv pip compile --upgrade`.
- Clarify active guidance where it previously blurred default Python 3.12 with the validated support
  window ending at Python 3.14.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-python-portability; reuse=extend; change=hosted and local
  portability matrices must cover every active Python minor from policy min through policy max,
  including Python 3.14; facet:surface=cli,schema; facet:lifecycle=validation
- `proof-baseline`: subject=dependency-floors; reuse=extend; change=generated requirements and locks
  must be refreshed through the existing SSOT workflow when dependency floors are advanced;
  facet:surface=schema; facet:lifecycle=validation

## Non-Goals

- No change to the runtime floor; Python 3.12 remains the default local command-plane interpreter.
- No Python 3.15 support claim.
- No root `uv` project environment, `uv.lock`, or alternate package-management authority.
- No wholesale optional-profile compatibility redesign beyond regenerating the tracked profiles.

## Impact

- CI will prove Python 3.12, 3.13, and 3.14 for portability-sensitive changes.
- Dependency lock refresh may move transitive packages forward where the resolver can prove
  compatibility with the declared Python support window.
