# Design: Guard canonical JSON rendering in proof-governed Python sources

______________________________________________________________________

## Context

The repository already defines canonical JSON storage through `pretty-format-json` and uses
ASCII-escaped JSON almost everywhere. The remaining gap is source-side: a Python generator or proof
script can still opt out with `ensure_ascii=False`, and commit hooks may rewrite the resulting JSON
only after upstream checks have passed.

That makes the stored artifact stable only by repair, not by construction.

______________________________________________________________________

## Decisions

1. Treat explicit `ensure_ascii=False` in repo Python sources as a proof-baseline violation.
1. Externalize scan scope through tracked policy so roots, suffixes, and exceptions stay auditable.
1. Scan Python AST instead of raw text so comments and string literals do not create false positives.
1. Run the gate in changed-only pre-commit and policy execution so failures are front-loaded.
1. Normalize the current residual source surfaces instead of seeding a permanent allowlist.

______________________________________________________________________

## Rejected Alternatives

- Rely on `pretty-format-json` to rewrite files after generation:
  rejected because proof should fail before commit drift is introduced.
- Limit the guard to DocOS modules only:
  rejected because the underlying invariant is repo-level canonical JSON, not one package.
- Use plain text grep for `ensure_ascii=False`:
  rejected because AST scanning is more precise and fits the repository's existing mechanistic checks.

______________________________________________________________________

## Verification

- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_json_rendering_policy.py tests/unit/scripts/test_check_json_rendering.py tests/unit/scripts/test_run_ty.py tests/unit/scripts/test_run_policy_steps_contracts.py tests/unit/scripts/test_run_policy_steps_scope.py tests/unit/scripts/test_check_notice_outputs.py::test_doc_freshness_emits_notice_when_archive_proposal_is_written tests/unit/scripts/test_check_notice_outputs.py::test_doc_freshness_archive_proposal_uses_canonical_json_escaping tests/unit/scripts/test_check_config_layout.py::test_check_tooling_repo_registries_reports_missing_files tests/unit/scripts/test_check_config_layout.py::test_check_tooling_repo_registries_accepts_valid_files`
- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/json_rendering_policy.py scripts/checks/check_json_rendering.py scripts/checks/check_doc_freshness.py scripts/run/policy/step_builder.py scripts/run/policy/step_catalog.py scripts/run/run_ty.py tests/unit/di_effect_tooling/test_json_rendering_policy.py tests/unit/scripts/test_check_json_rendering.py tests/unit/scripts/test_check_config_layout.py tests/unit/scripts/test_run_policy_steps_contracts.py tests/unit/scripts/test_run_policy_steps_scope.py`
- `python -m scripts.checks.check_json_rendering`
- `python -m scripts.checks.check_config_layout`
- `python -m scripts.generate.generate_quality_tool_inventory --check`
- `python -m scripts.generate.generate_governance_mapping --check`
- `python -m scripts.checks.check_module_layout --changed-only`
- `python -m scripts.checks.check_visibility_paths --changed-only`
- `python -m scripts.checks.check_spec_deltas`
- `openspec validate --changes`
