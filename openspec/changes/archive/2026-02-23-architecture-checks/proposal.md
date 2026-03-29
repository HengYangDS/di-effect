---
id: CHG-20260223-architecture-checks
status: accepted
owner: unassigned
date: 2026-02-23
summary: Add Import Linter contracts (compat/core isolation), Grimp JSON + Mermaid/GraphViz export, Pyreverse.
links:
  spec: openspec/specs/README.md#architecture-oriented
  decision: docs/dec/accepted/dec-004-architecture-checks-python.md
ssot_refs: []
---

# Add Python Architecture Checks

---

## Summary

Add Import Linter contracts (compat/core isolation), Grimp JSON + Mermaid/GraphViz export, Pyreverse
diagrams, and dev-only security/dependency checks (Bandit, pip-audit, Pydeps, Pyan). Add docstring
coverage via docstr-coverage (replacing interrogate to avoid the `py` dependency flagged by
pip-audit), wire it into policy gates, and fill missing core API docstrings to meet the threshold.
Add import smoke tests that reset modules before execution to keep runpy outputs stable. Add
myst-parser as a dev dependency for SSOT anchor validation. Harden dynamic SQL identifier handling
and API scheme validation, and scope Bandit defaults to production packages. Document the new
architecture/analysis runners in the runbook.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [openspec/specs/](../../../specs)
- openspec/decisions/
- [openspec/changes/](../..)
- [scripts/](../../../../scripts)
- [.config/](../../../../.config)
- [pyproject.toml](../../../../pyproject.toml)
- docs/ssot/guides/reference/runbook-registry.md

---

## Spec Delta

- [OpenSpec architecture-oriented spec group](../../../specs/README.md#architecture-oriented)
- [docs/dec/accepted/dec-004-architecture-checks-python.md](../../../../docs/dec/accepted/dec-004-architecture-checks-python.md)

---

## Risks

- Import contracts may require iteration to avoid false positives.
- Grimp diagrams can grow large for broad package scopes.
- Security/dependency audits may flag new findings in existing code or lockfiles.
- Pyan uses a best-effort fallback for unknown inner scopes (list comprehensions may be skipped).
- Docstr-coverage thresholds may need tuning after swapping docstring tooling.

---

## Validation

- `python -m scripts.run.run_import_linter`
- `python -m scripts.run.run_pyreverse -- di_effect_core`
- `python -m scripts.run.run_grimp -- di_effect_core`
- `python -m scripts.run.run_grimp -- di_effect_core --mermaid var/artifacts/diagrams/grimp/import-graph.mmd`
- `python -m scripts.run.run_grimp -- di_effect_core --graphviz var/artifacts/diagrams/grimp/import-graph.dot`
- `python -m scripts.run.run_bandit`
- `python -m scripts.run.run_pip_audit`
- `python -m scripts.run.run_docstr_coverage`
- `python -m scripts.run.run_pydeps -- packages/di-effect-core/src`
- `python -m scripts.run.run_pyan -- packages/di-effect-core/src`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Import Linter cache now defaults to `var/cache/import-linter` (root cache removed).
- Root-level `.import_linter_cache` is now treated as a non-canonical artifact and cleaned on
  demand.

- Import Linter includes external packages to enable extension isolation checks.
- Pyan applies a safety patch to skip unsupported inner scopes.
- Docstring coverage now uses docstr-coverage; config lives at
  `.config/lint/python/docstr-coverage.yaml`.

- Docstr-coverage writes to `var/reports/quality/docstr-coverage.txt` by default.
- Docstr-coverage skips magic/init methods and ignores wrapper-style inner functions to reduce
  noise.

- Doc anchor checks require myst-parser via dev requirements.
- Non-security hash usage in exports/cache tooling now uses SHA-256; expect cache and export
  identifiers to change compared to prior SHA-1/MD5 values.

- Bandit defaults now scan `packages/` only; scan scripts with
  `python -m scripts.run.run_bandit --targets scripts`.

- Architecture/analysis runners are now listed in the runbook for quick access.
- Dynamic SQL helpers now validate table/column identifiers and reject invalid names.
- API connector now rejects non-http/https schemes; jitter uses non-crypto randomness by design.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
