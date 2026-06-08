# Proposal: absorb-design-prep-doc-uniqueness-policy

---

## Why

The retained design-prep queue includes a useful DocOS uniqueness policy refinement: DolphinDB DDL
template leaves intentionally share metadata and placeholder scaffolding and should be governed by
template review rather than generic duplicate-prose matching. Current `dev` already has a strict
policy loader for `.config/tooling/repo/doc_uniqueness.toml`, but the runtime did not consume that
policy, so the retained config delta would be dead if copied alone.

---

## What Changes

In scope:

- Wire the package-owned doc-uniqueness runtime to the existing policy helper.
- Apply policy `skip_filenames` and `skip_path_substrings`.
- Normalize code fences, Markdown links, and whitespace before duplicate comparison.
- Use policy `threshold`, `max_pairs`, and `min_length_ratio` for near-duplicate detection.
- Add the retained DolphinDB DDL template skip substring to tracked policy.
- Mark the retained design-prep config path as absorbed.

Out of scope:

- Replacing DocOS uniqueness with a semantic embedding or LLM similarity engine.
- Changing generated documentation policy.
- Resolving unrelated config-policy entries.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-uniqueness-policy; reuse=extend; change=DocOS uniqueness
  runtime consumes tracked policy filters and normalization thresholds; facet:lifecycle=runtime;
  facet:surface=docs,config,tests

---

## Impact

- Affected code/config/tests:

  - `.config/tooling/repo/doc_uniqueness.toml`
  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/corpus/uniqueness.py`
  - `tests/unit/di_effect_tooling/docs/quality/corpus/test_uniqueness_runtime.py`

- Interfaces, migrations, or operational risks:

  - Existing exact duplicate findings remain.
  - Near-duplicate findings now use the already-tracked threshold and length-ratio policy.
  - Warn-only behavior remains unchanged.
