# Design: Retire doc-format baseline shell

______________________________________________________________________

## Context

`doc_format.toml` still advertised `docs/.format_baseline.txt` as the default suppression file,
but the repository no longer tracks that file. The old contract left `check_doc_format` in an
ambiguous state: default execution looked like it had a baseline, while explicit custom baseline
paths were silently treated as empty when missing.

______________________________________________________________________

## Decisions

### Keep the policy key but allow a blank tracked value

`doc_format.toml` keeps the `limits.baseline_path` key and stores `""` when no tracked baseline is
active. The loader converts blank text to `None`, which preserves strict TOML shape validation
without inventing a second schema just for optional paths.

### Separate default baseline behavior from caller-supplied paths

`check_doc_format` records whether `baseline` still comes from the declared CLI default after
config/env application. Missing default baselines are treated as an empty suppression set, while
missing caller-supplied paths fail fast. This matches the repository rule already used for other
retired baseline and exception shells.

### Keep baseline refresh explicit

`--update-baseline` still requires a concrete output path. When no tracked default baseline exists,
callers must pass `--baseline <path>` if they want to materialize an ad hoc comparison file.

______________________________________________________________________

## Validation

- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py scripts/checks/check_doc_format.py tests/unit/di_effect_tooling/test_doc_format_policy.py tests/unit/scripts/test_check_doc_format.py`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_doc_format_policy.py tests/unit/scripts/test_check_doc_format.py`
- `python -m scripts.run.run_policy --mode full`
