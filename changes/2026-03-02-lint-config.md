# Lint Config Integration (Shell/YAML/JSON/TOML)

## Date

2026-03-02

---

## Summary

- Add shell/YAML/JSON/TOML format+lint hooks (shfmt, shellcheck, pretty-format-yaml/json,
  yamllint, taplo).
- Add corresponding lint configs under `.config/lint/{yaml,toml}`.
- Run pre-commit once to normalize configs; follow-up fixes pending.


**From Updates:**



- Added `nbstripout` for notebooks, `check-jsonschema` for `resources/schema/*.json`, and
  `gitleaks` secrets scan.

---

## Impacted Modules

- `.pre-commit-config.yaml`
- `.config/lint/{yaml,toml}/`
- Shell bootstrap scripts (Airflow/Prefect)

---

## Spec Delta

- None.

---

## Risks

- YAML prettifier may reorder keys; monitor for unintended config changes.

---

## Validation

- `python -m pre_commit run --all-files` (fails only on compliance report stale)

---

## Migration Notes

- None.
