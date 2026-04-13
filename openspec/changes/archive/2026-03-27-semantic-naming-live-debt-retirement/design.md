# Design: Remaining live naming debt retirement

______________________________________________________________________

## Context

Wave 1 removed the highest-traffic historical names, but four live paths still remained behind
semantic naming exceptions:

- `bp-016-p8-final-acceptance-and-baseline-freeze.md`
- `aar-021-target-end-state-final-design.md`
- `aar-028-post-029-adrs-current.md`
- `aar-029-final-adr-shape-current.md`

These were no longer merely historical artifacts. They still appeared in live registry rows,
generated catalogs, blueprint authority chains, and ADR audit report navigation.

At the same time, `scripts.docs.generate_ssot_views` still defaulted to `registry-md` source even
though active automation already standardized on `--source filesystem`. That left a quiet split
between the canonical workflow and the script default.

______________________________________________________________________

## Decisions

### Retire the last live naming exceptions instead of carrying them forward

The remaining live exception-backed files are renamed to stable object identities:

- blueprint checkpoint -> acceptance closeout and baseline freeze;
- target design appendix -> target architecture;
- evolving ADR set appendix -> post-029 ADR snapshot; and
- ADR topology appendix -> ADR set shape snapshot.

This reduces the exception inventory to zero on the live governed surface.

### Use snapshot semantics for audit appendices that record time-bound state

The ADR audit appendices previously used `current` and `final` to describe a time-bound view. Those
words were rhetorical and unstable. `snapshot` preserves the meaning that the appendix records a
frozen view captured by the audit without pretending the path itself tracks a moving present tense.

### Preserve current-truth identity through registry-first rename waves

The registry remains the identity anchor. The four Doc IDs are kept stable while paths and titles
move to semantically faithful names. Redirects provide compatibility only for the retirement
window; live references move to the new paths in the same wave.

### Make filesystem the default DocOS registry sync source

The repository already standardized active rollout automation on `--source filesystem`. The script
default now matches that canonical workflow. `registry-md` remains available only as an explicit
compatibility mode rather than an implicit current-truth source.

### Extend retired-path normalization to prevent backsliding

`normalize_research_legacy_links.py` learns the retired live paths so stale references can be
rewritten automatically during later docs maintenance. This turns rename debt retirement into a
reusable hygiene mechanism rather than a one-time manual cleanup.

______________________________________________________________________

## Validation

- `python -m scripts.sync.sync_cli_inventory`
- `python -m scripts.docs.generate_ssot_views --source filesystem`
- `python -m scripts.docs.generate_docos_artifacts`
- `python -m scripts.checks.check_non_semantic_naming`
- `python -m scripts.checks.check_doc_naming`
- `python -m scripts.checks.check_doc_filename_casing`
- `python -m scripts.docs.generate_ssot_views --source filesystem --check`
- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_semantic_naming_policy.py tests/unit/scripts/test_generate_ssot_views.py tests/unit/scripts/test_normalize_research_legacy_links.py`
- `openspec validate --changes`
