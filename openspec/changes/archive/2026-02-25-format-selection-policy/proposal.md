---
id: CHG-20260225-format-selection-policy
status: accepted
owner: unassigned
date: 2026-02-25
summary: Formalize format selection rules (JSON/TOML/YAML + conditional formats) in SSOT.
links:
  spec:
  decision:
ssot_refs: []
---

# Format Selection Policy Enforcement

---

## Summary

- Formalize format selection rules (JSON/TOML/YAML + conditional formats) in SSOT.
- Enforce format selection with a new policy check and gate integration.
- Normalize external links and ignore internal GitLab redirects for linkcheck stability.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `docs/ssot/guides/reference/format-selection-guide.md`
- [scripts/checks/check_format_selection.py](../../../../scripts/checks/check_format_selection.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [docs/conf.py](../../../../docs/conf.py)
- `docs/ssot/00_DEPLOYMENT_CHECKLIST.md`
- `docs/ssot/.size_exemptions.txt`

---

## Spec Delta

- Add a deterministic format selection guide and decision tree.
- Add a repo gate that fails on non-tool-bound YAML/XML/INI/other formats outside approved paths.
- Normalize redirecting external links in SSOT and ignore internal GitLab redirects in linkcheck.

---

## Risks

- New format-selection gate may flag non-canonical files until migrated or scoped to tool paths.
- Linkcheck ignore for internal GitLab could hide real link issues on that host.

---

## Validation

- `python -m scripts.checks.check_format_selection`
- `python -m scripts.run.run_doc_checks --log-json`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Keep canonical data in TOML/JSON; restrict other formats to tool-bound directories.
- Update external links to their canonical targets to avoid linkcheck redirects.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
