# Proposal: Fix Pre-Push Portability Import

---

## Why

The protected branch publication retry still failed before remote mutation because the full policy
lane rejected a direct `typing.Protocol` import in a changed test helper. The repository portability
contract requires `typing_extensions` for backported typing surfaces.

This change makes the pre-push portability import gate clean before retrying remote publication.

---

## What Changes

In scope:

- Replace the direct `typing.Protocol` import with `typing_extensions.Protocol`.
- Record the pre-push portability import behavior in the proof lane specification.

Out of scope:

- Changing portability import policy.
- Changing branch publication policy.
- Changing CLI output helper behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-portability-import-check; reuse=extend; change=branch
  publication proof lanes must block remote mutation when portability import policy fails;
  facet:lifecycle=validation; facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `tests/_cli_output.py`
  - `di-effect repo check portability imports`
  - `di-effect repo task-branch closeout`

- Interfaces, migrations, or operational risks:

  - No runtime interface changes.
  - The local full policy lane remains authoritative before protected branch publication.
