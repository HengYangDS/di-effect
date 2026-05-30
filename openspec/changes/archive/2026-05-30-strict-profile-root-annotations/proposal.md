# Proposal: strict-profile-root-annotations

## Why

The 2026-05-30 protected-branch push attempt was blocked before remote mutation by the full strict
quality audit. The remaining diagnostics were missing Ruff annotation coverage in root bootstrap
surfaces: pytest configuration and repo path bootstrap host-env handoff.

Those files are not compatibility exceptions. They are active startup/proof surfaces, so their type
shape must converge under the same Python 3.12 strict profile rather than relying on a skipped
publication gate.

## What Changes

- Add explicit return, dynamic-call boundary, and returned issue-shape annotations to the root
  pytest metadata-validation fixture.
- Add a type-checking-only host-env status return annotation to root path bootstrap without adding
  startup-time package imports.
- Extend the existing proof-baseline strict Ruff requirement with the root bootstrap annotation
  scenario surfaced by pre-push.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-root-bootstrap-annotations; reuse=extend; change=full strict Ruff
  profiles treat root pytest and repo path bootstrap annotation diagnostics as publication blockers;
  primary invariant=active root bootstrap surfaces must satisfy Python 3.12 strict typing shape
  without exception budgets; reason=protected branch pre-push found remaining annotation residue
  before remote mutation; facet:surface=cli; facet:lifecycle=validation

## Non-Goals

- No package dependency change.
- No runtime handoff behavior change.
- No exception budget or strict-audit skip.

## Impact

- Full strict quality profiles can pass root bootstrap annotation checks before branch publication.
- The fix preserves bootstrap import lightness by keeping the host-env status type import under
  `TYPE_CHECKING`.
