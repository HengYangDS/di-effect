# Proposal: py312-requirements-projection-boundary

---

## Why

After the Python 3.12+ dependency refresh, several generated requirements projections and docs still
looked like independent dependency authorities or preserved runtime-floor compatibility language.
The MCP managed venv helper also accepted removed runtime versions even though the repository
runtime floor is Python 3.12.

The refresh should close those residues without changing package dependency ownership: pyproject
metadata remains the source of truth, and requirements files remain generated install projections.

---

## What Changes

In scope:

- Add explicit role/authority comments to generated requirements projections.
- Declare optional profile role descriptions in `pyproject.toml`.
- Raise the managed MCP venv interpreter floor to Python 3.12.
- Remove stale runtime-floor compatibility wording from active docs and tests.
- Keep policy helper models on the repo-standard `attrs.frozen` declaration style while touching the
  same governance surfaces.

Out of scope:

- Adding new dependency groups.
- Changing the Python portability matrix.
- Making optional broad profiles framework-admission authority.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=py312-requirements-projection-boundary; reuse=extend; change=Python
  3.12+ requirements projections describe their non-authoritative role, optional profile metadata
  records resolver-lane semantics, and managed MCP venv creation rejects runtime floor interpreters;
  facet:surface=requirements,mcp,docs; facet:consumer=maintainer

---

## Impact

- Affected code/config/docs:

  - Path:

    ```text
    pyproject.toml
    .config/requirements/README.md
    .config/requirements/requirements-*.txt
    packages/*/requirements.txt
    packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/host/venv.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/**
    packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/*.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/groups/optional.py
    docs/adr/**
    docs/guides/reference/**
    tests/unit/di_effect_tooling/test_mcp_venv.py
    ```

- Validation:

  - `di-effect repo openspec official validate py312-requirements-projection-boundary --strict`
  - `pytest tests/unit/di_effect_tooling/test_mcp_venv.py`
  - `di-effect repo requirements dev --check`
  - `di-effect repo requirements optional-groups --check`
