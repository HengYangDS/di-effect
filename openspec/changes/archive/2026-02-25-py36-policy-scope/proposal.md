---
id: CHG-20260225-py36-policy-scope
status: accepted
owner: unassigned
date: 2026-02-25
summary: Added path-scoped CLI support to the Python 3.6 compatibility gate.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Py36 Scope And CI Refresh

---

## Summary

- Added path-scoped CLI support to the Python 3.6 compatibility gate.
- Scoped the policy py36 check to changed Python files under package src/examples/tests/scripts.
- Improved CLI inventory sentence parsing for decimal versions.
- Scoped changed-only CLI gates to CLI app/tooling changes and narrowed CLI smoke targets.
- Scoped CLI completion checks to changed CLI targets when available.
- Added an optional CLI smoke cache and skipped [openspec/changes/](../../) markdown
  checks in fast policy runs.
- Added markdownlint caching for fast policy runs.
- Added mdformat caching for fast policy runs.
- Added markdown structure caching for fast policy runs.
- Added markdown format caching for fast policy runs.
- Added markdown line-break caching for fast policy runs.
- Added CLI inventory caching for fast policy runs.
- Added CLI completions caching for fast policy runs.
- Optimized CLI completions cache fingerprinting for path-scoped runs.
- Avoided CLI inventory parsing when computing CLI completions cache inputs.
- Reduced CLI smoke inventory overhead and tightened its cache fingerprint.
- Added module layout caching for fast policy runs.
- Added BOM/line ending caching for fast policy runs.
- Scoped BOM/line ending checks to changed text files in changed-only runs.
- Tightened CLI inventory cache inputs to CLI scripts and inventory logic.
- Avoided CLI inventory docstring parsing when generating completions.
- Parallelized completion rendering with configurable jobs.
- Parallelized CLI inventory parsing with configurable jobs.
- Added CLI script detection caching for faster CLI gates.
- Added CLI inventory docstring caching and optional format skip.
- Added CLI config/framework caches and CLI plugins cache.
- CLI inventory fingerprinting now prefers docstring hashes when cached.
- Added plugin manifest and non-canonical artifact path caches.
- Added local policy mode to skip IDE/config layout when unchanged.
- Local policy mode now reuses fast-policy cache overrides.
- Refreshed the runbook CLI inventory entry for the py36 gate.
- Added docs and architecture jobs to the GitHub Actions template.

**From Notes:**

- Changed-only policy runs skip the py36 gate when no relevant Python files changed.
- CLI inventory now preserves version decimals like 3.6 in the purpose field.
- CLI smoke/inventory/completions now skip when no CLI app or tooling changes are detected.
- CLI smoke can reuse cached results for unchanged CLI scripts in fast policy runs.
- Markdown lint can reuse cached results for unchanged markdown targets in fast policy runs.
- Markdown format can reuse cached results for unchanged markdown targets in fast policy runs.
- Markdown structure can reuse cached results for unchanged markdown targets in fast policy runs.
- Markdown format checks can reuse cached results for unchanged markdown targets in fast policy
  runs.
- Markdown line-break checks can reuse cached results for unchanged markdown targets in fast policy
  runs.
- CLI inventory checks can reuse cached results for unchanged CLI sources in fast policy runs.
- CLI completions can reuse cached results for unchanged CLI targets in fast policy runs.
- CLI completions now compute cache inputs from path-scoped targets without scanning the full repo.
- CLI completions cache inputs now reuse the CLI script inventory scan without docstring parsing.
- CLI smoke entries now reuse the CLI script inventory scan without docstring parsing.
- CLI smoke cache fingerprints now use file stats and include the doctor CLI module.
- CLI inventory can parse in parallel via `DI_EFFECT_CLI_INVENTORY_JOBS`.
- Module layout checks can reuse cached results for unchanged changed-only targets in fast policy
  runs.
- BOM/line ending checks can reuse cached results for unchanged sources in fast policy runs.
- BOM/line ending checks are path-scoped in changed-only policy runs.
- CLI inventory cache inputs now avoid unrelated script changes.
- CLI completions now reuse the CLI script inventory scan without docstring parsing.
- CLI completions can render in parallel via `--jobs` or `DI_EFFECT_COMPLETIONS_JOBS`.
- CLI script detection can reuse cached results via `DI_EFFECT_CLI_SCRIPT_CACHE`.
- CLI inventory can reuse cached docstrings for unchanged CLI scripts.
- CLI inventory can skip mdformat when the inventory block is unchanged.
- CLI inventory fingerprinting uses docstring hashes when the docstring cache is enabled.
- CLI config/framework checks can reuse cached results in fast policy runs.
- CLI plugins checks can reuse cached results in fast policy runs.
- Plugin manifest schema checks can reuse cached results in fast policy runs.
- Non-canonical artifact path checks can reuse cached results in fast policy runs.
- Local policy mode skips IDE/config layout checks when those areas are unchanged.
- Local policy mode reuses fast-policy cache overrides for cacheable checks.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_py36_compat.py](../../../../scripts/checks/check_py36_compat.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- scripts/\_shared/\_cli_inventory.py
- [scripts/checks/check_cli_completions.py](../../../../scripts/checks/check_cli_completions.py)
- [scripts/generate/generate_completions.py](../../../../scripts/generate/generate_completions.py)
- [scripts/checks/check_cli_smoke.py](../../../../scripts/checks/check_cli_smoke.py)
- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
- [scripts/checks/check_bom.py](../../../../scripts/checks/check_bom.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [scripts/checks/check_markdown_structure.py](../../../../scripts/checks/check_markdown_structure.py)
- [scripts/checks/check_markdown_format.py](../../../../scripts/checks/check_markdown_format.py)
- [scripts/checks/check_markdown_line_breaks.py](../../../../scripts/checks/check_markdown_line_breaks.py)
- [scripts/sync/sync_cli_inventory.py](../../../../scripts/sync/sync_cli_inventory.py)
- [docs/guides/reference/runbook-registry.md](../../../../docs/guides/reference/runbook-registry.md)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)

---

## Spec Delta

- The py36 compatibility gate accepts optional path arguments for scoped runs.
- CLI completion tooling accepts optional path arguments for scoped checks.
- Fast policy runs skip [openspec/changes/](../../) markdown checks unless
  `DI_EFFECT_POLICY_CHANGES_MD=1`.
- CLI smoke caching uses `DI_EFFECT_CLI_SMOKE_CACHE` (and optional
  `DI_EFFECT_CLI_SMOKE_CACHE_PATH`).
- Markdown lint caching uses `DI_EFFECT_MARKDOWN_LINT_CACHE` (and optional
  `DI_EFFECT_MARKDOWN_LINT_CACHE_PATH`).
- Markdown format caching uses `DI_EFFECT_MDFORMAT_CACHE` (and optional
  `DI_EFFECT_MDFORMAT_CACHE_PATH`).
- Markdown structure caching uses `DI_EFFECT_MARKDOWN_STRUCTURE_CACHE` (and optional
  `DI_EFFECT_MARKDOWN_STRUCTURE_CACHE_PATH`).
- Markdown format check caching uses `DI_EFFECT_MARKDOWN_FORMAT_CACHE` (and optional
  `DI_EFFECT_MARKDOWN_FORMAT_CACHE_PATH`).
- Markdown line-break caching uses `DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE` (and optional
  `DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE_PATH`).
- CLI inventory caching uses `DI_EFFECT_CLI_INVENTORY_CACHE` (and optional
  `DI_EFFECT_CLI_INVENTORY_CACHE_PATH`).
- CLI completions caching uses `DI_EFFECT_CLI_COMPLETIONS_CACHE` (and optional
  `DI_EFFECT_CLI_COMPLETIONS_CACHE_PATH`).
- CLI inventory parsing supports `DI_EFFECT_CLI_INVENTORY_JOBS`.
- CLI script detection caching uses `DI_EFFECT_CLI_SCRIPT_CACHE` (and optional
  `DI_EFFECT_CLI_SCRIPT_CACHE_PATH`).
- CLI inventory timing output uses `DI_EFFECT_CLI_INVENTORY_TIMING`.
- CLI inventory docstring caching uses `DI_EFFECT_CLI_DOCSTRING_CACHE` (and optional
  `DI_EFFECT_CLI_DOCSTRING_CACHE_PATH`).
- CLI inventory can skip formatting when unchanged via
  `DI_EFFECT_CLI_INVENTORY_SKIP_FORMAT_IF_UNCHANGED`.
- CLI config wiring caching uses `DI_EFFECT_CLI_CONFIG_CACHE` (and optional
  `DI_EFFECT_CLI_CONFIG_CACHE_PATH`).
- CLI framework caching uses `DI_EFFECT_CLI_FRAMEWORK_CACHE` (and optional
  `DI_EFFECT_CLI_FRAMEWORK_CACHE_PATH`).
- CLI plugins caching uses `DI_EFFECT_CLI_PLUGINS_CACHE` (and optional
  `DI_EFFECT_CLI_PLUGINS_CACHE_PATH`).
- Plugin manifest schema caching uses `DI_EFFECT_PLUGIN_MANIFEST_CACHE` (and optional
  `DI_EFFECT_PLUGIN_MANIFEST_CACHE_PATH`).
- Non-canonical artifact path caching uses `DI_EFFECT_ARTIFACT_PATHS_CACHE` (and optional
  `DI_EFFECT_ARTIFACT_PATHS_CACHE_PATH`).
- Local policy mode supports `DI_EFFECT_POLICY_MODE=local` (or `--mode local`).
- Local policy mode reuses fast-policy cache env overrides.
- Module layout caching uses `DI_EFFECT_MODULE_LAYOUT_CACHE` (and optional
  `DI_EFFECT_MODULE_LAYOUT_CACHE_PATH`).
- BOM/line ending caching uses `DI_EFFECT_BOM_CACHE` (and optional `DI_EFFECT_BOM_CACHE_PATH`).
- BOM/line ending checks accept optional path arguments for changed-only runs.

---

## Risks

- Low; scoping may skip Python files outside the default package/examples/tests/scripts roots.

---

## Validation

- python -m scripts.run.run_policy --fast

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
