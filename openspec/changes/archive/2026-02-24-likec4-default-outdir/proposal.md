---
id: CHG-20260224-likec4-default-outdir
status: accepted
owner: unassigned
date: 2026-02-24
summary: Default LikeC4 Mermaid output to `var/artifacts/likec4` when using the wrapper.
links:
  spec:
  decision:
ssot_refs: []
---

# LikeC4 Default Output Directory

---

## Summary

- Default LikeC4 Mermaid output to `var/artifacts/likec4` when using the wrapper.
- Clean default output dir on each run (opt out with `DI_EFFECT_LIKEC4_CLEAN=0`).
- Add optional CI gating and runbook guidance for LikeC4 Mermaid generation.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/run/run_likec4.py`
- [tools/likec4/README.md](../../../../tools/likec4/README.md)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- None.

---

## Risks

- Low: wrapper injects `--outdir` only for `gen mermaid` when not already set.
- Low: default clean step deletes only `var/artifacts/likec4` (opt out via env).

---

## Validation

- `python -m scripts.run.run_likec4 -- gen mermaid --cwd tools/likec4/models`
- `python -m scripts.sync.update_design_doc_counts`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
