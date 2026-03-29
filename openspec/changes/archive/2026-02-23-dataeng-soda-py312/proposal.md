---
id: CHG-20260223-dataeng-soda-py312
status: accepted
owner: unassigned
date: 2026-02-23
summary: Limit the dataeng soda extra to Python >=3.9,\<3.12 because dask-sql lacks Python 3.12 wheels on.
links:
  spec:
  decision:
ssot_refs: []
---

# Constrain Soda Dataeng Extras on Python 3.12

---

## Summary

Limit the dataeng soda extra to Python >=3.9,\<3.12 because dask-sql lacks Python 3.12 wheels on
Windows. The py312 dataeng lock now contains only shared constraints; compile with Python 3.11 to
pin soda dependencies.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-dataeng/pyproject.toml](../../../../packages/di-effect-dataeng/pyproject.toml)
- [.config/requirements/requirements-optional-pydantic2-dataeng.txt](../../../../.config/requirements/requirements-optional-pydantic2-dataeng.txt)
- [.config/requirements/requirements-optional-pydantic2-dataeng.lock](../../../../.config/requirements/requirements-optional-pydantic2-dataeng.lock)
- [.config/requirements/README.md](../../../../.config/requirements/README.md)

---

## Spec Delta

- None.

---

## Risks

- Users on Python 3.12 cannot install the soda extra without a separate \<3.12 environment.

---

## Validation

```bash
uv pip compile --python 3.12 .config/requirements/requirements-optional-pydantic2-dataeng.txt \
  -o .config/requirements/requirements-optional-pydantic2-dataeng.lock
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Recompile the dataeng lock with Python 3.11 when soda dependencies are required on Windows.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
