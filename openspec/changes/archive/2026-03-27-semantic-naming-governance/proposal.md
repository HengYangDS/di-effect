# Proposal: Govern semantic Markdown naming through shared policy

______________________________________________________________________

## Intent

Unify governed-doc naming, repo-wide Markdown filename casing, and generated documentation artifact
paths under the tracked doc naming policy so semantic naming rules no longer drift across scripts.

______________________________________________________________________

## Scope

In scope:

- extend the tracked doc naming policy with the governed docs root, live docs convention files,
  repo-wide Markdown convention files, and root-level allowlist paths;
- make `check_doc_naming.py`, `check_doc_filename_casing.py`, and policy runners consume those
  shared naming surfaces; and
- rename generated DocOS health-report output to the governed kebab-case path so generated docs
  follow the same semantic naming contract.

Out of scope:

- changing document content semantics beyond naming and generated artifact paths;
- introducing new naming regex families outside the tracked policy surface; and
- loosening the non-semantic naming gate for unrelated files or OpenSpec slugs.

______________________________________________________________________

## Approach

Promote doc naming from script-local literals to a shared repository policy. Split convention
allowlists by governed-doc versus repo-wide Markdown use cases, thread those values through
filename-casing and doc-naming checks, and refresh generated surfaces/tests that depend on the
governed filenames.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=governed docs and repo-wide Markdown naming checks must share
  policy-driven convention inventories and semantic generated artifact paths

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/doc_naming.toml](../../../../.config/tooling/repo/doc_naming.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py)
  - [scripts/checks/check_doc_naming.py](../../../../scripts/checks/check_doc_naming.py)
  - [scripts/checks/check_doc_filename_casing.py](../../../../scripts/checks/check_doc_filename_casing.py)
  - [scripts/run/doc_checks_plan.py](../../../../scripts/run/doc_checks_plan.py)
  - [scripts/run/policy/change_flags.py](../../../../scripts/run/policy/change_flags.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/docs/generate_health_report.py](../../../../scripts/docs/generate_health_report.py)
  - [tests/unit/di_effect_tooling/test_doc_naming_policy.py](../../../../tests/unit/di_effect_tooling/test_doc_naming_policy.py)
  - [tests/unit/scripts/test_check_doc_naming.py](../../../../tests/unit/scripts/test_check_doc_naming.py)
  - [tests/unit/scripts/test_check_doc_filename_casing.py](../../../../tests/unit/scripts/test_check_doc_filename_casing.py)

- Interfaces, migrations, or operational risks:

  - Naming allowlists now come from one tracked policy surface instead of script-local constants.
  - Generated DocOS health reporting moves to `docs/_meta/health-report.md`, so callers must stop
    targeting the legacy underscore path.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
