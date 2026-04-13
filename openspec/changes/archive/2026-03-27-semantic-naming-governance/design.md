# Design: Semantic naming governance

______________________________________________________________________

## Context

The repository had split naming logic across several scripts:

- governed-doc naming was configured in `doc_naming.toml`;
- repo-wide Markdown casing still hard-coded its convention filenames and root exceptions; and
- generated DocOS health reporting wrote to an underscore filename that no longer matched the
  semantic kebab-case convention enforced elsewhere.

This created policy drift: changing one naming rule meant updating multiple scripts and generated
artifacts by hand.

______________________________________________________________________

## Decisions

### Separate governed-doc conventions from repo-wide Markdown conventions

The tracked naming policy now keeps:

- `scope.governed_root` for the docs root enforced by `check_doc_naming.py`;
- `allow.exempt` for live convention filenames allowed within the governed docs tree;
- `allow.repo_convention_files` for repo-wide uppercase Markdown filenames such as `SKILL.md`; and
- `allow.root_allow_files` for exact repo-root exceptions such as `AGENTS.md`.

This preserves one naming source of truth without forcing doc-root rules onto the whole repository.

### Make naming checks consume shared policy values

`check_doc_naming.py` validates that configured governed-doc convention filenames still exist under
the governed docs root. `check_doc_filename_casing.py` uses the repo-wide convention allowlist and
accepts explicit path scoping from policy runners. Policy planning and change-flag surfaces now
wire these checks through the shared naming contract.

### Rename generated health reporting to a semantic path

The DocOS health report output moves from `docs/_meta/health_report.md` to
`docs/_meta/health-report.md` so generated docs follow the same kebab-case semantics as governed
Markdown files.

______________________________________________________________________

## Validation

- `python -m ruff format` on changed Python policy/check/test surfaces
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_doc_naming_policy.py tests/unit/scripts/test_check_doc_naming.py tests/unit/scripts/test_check_doc_filename_casing.py tests/unit/scripts/test_check_openspec_change_completeness.py tests/unit/scripts/test_check_spec_deltas.py`
- `python -m scripts.run.run_policy --mode full`
