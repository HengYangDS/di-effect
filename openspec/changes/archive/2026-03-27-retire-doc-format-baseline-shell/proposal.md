# Proposal: Retire doc-format baseline shell

______________________________________________________________________

## Intent

Remove the stale default `doc_format` baseline contract once the repository no longer carries a
tracked baseline file for grandfathered documentation-format debt.

______________________________________________________________________

## Scope

In scope:

- clear the default `doc_format` baseline path from tracked repository policy;
- make `check_doc_format` treat a missing default baseline as an empty suppression set; and
- keep explicit custom baseline paths and `--update-baseline` flows supported with fail-fast
  validation when the caller points to a missing file.

Out of scope:

- changing documentation-format rule semantics beyond baseline loading behavior;
- introducing a replacement tracked doc-format baseline file; and
- removing unrelated proof-baseline artifacts such as the format-compliance diff baseline.

______________________________________________________________________

## Approach

Convert doc-format baseline handling from "implicit tracked shell path" mode to optional default
configuration. Store a blank tracked baseline token, map blank policy values to `None`, and teach
the CLI to distinguish default baseline resolution from caller-supplied custom baseline paths.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=retire tracked doc-format baseline shell so default doc-format checks no
  longer rely on a zero-entry placeholder while explicit custom baseline paths remain supported

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/doc_format.toml](../../../../.config/tooling/repo/doc_format.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py)
  - [scripts/checks/check_doc_format.py](../../../../scripts/checks/check_doc_format.py)
  - [tests/unit/di_effect_tooling/test_doc_format_policy.py](../../../../tests/unit/di_effect_tooling/test_doc_format_policy.py)
  - [tests/unit/scripts/test_check_doc_format.py](../../../../tests/unit/scripts/test_check_doc_format.py)

- Interfaces, migrations, or operational risks:

  - Default doc-format runs stop advertising a tracked baseline path when no tracked baseline file
    exists.
  - Explicit custom baseline paths remain available for manual comparison and now fail fast when
    the pointed file is missing.

______________________________________________________________________

## Affected Specs

- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
