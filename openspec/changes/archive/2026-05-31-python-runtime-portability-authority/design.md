# Design: Python Runtime Portability Authority

---

## Context

The repository has several legitimate Python-version consumers:

- `pyproject.toml` publishes package/tool Python policy.
- hosted and generated CI files select default job images and portability matrices.
- local CI emulators mirror hosted runtime lanes.
- `.config/tooling/repo/python_portability_authority.toml` already owns Python portability
  governance, but only for scan/import authority, not runtime epoch semantics.

The design keeps the existing policy file and checker family instead of adding a new runtime
registry.

---

## Decisions

### Runtime epoch is declared by the portability authority policy

Add a `[runtime]` table with:

- `floor`: the active runtime floor.
- `default`: the non-portability runtime default.
- `portability_lanes`: the exact supported proof lanes.
- `tool_targets`: `tool.di_effect.python` keys that must stay on the runtime floor.

The default repo state is `floor = "3.12"`, `default = "3.12"`, and
`portability_lanes = ["3.12", "3.13", "3.14"]`.

### Package and CI surfaces are projections

`pyproject.toml` remains the package/tool projection consumed by package managers and tools, but the
CI runtime checker proves that its Python policy matches the runtime authority:

- `min`, `default`, `ruff`, `mypy`, and `ty` match the active runtime floor/default.
- `max` matches the last authority-declared portability lane.
- default CI jobs use the authority default.
- explicit portability matrix jobs contain exactly the authority-declared lanes.

### CI runtime helper uses the authority for default checks

`.config/ci/scripts/check_python_runtime.sh` reads the authority default for non-matrix checks and
validates matrix `PYTHON_VERSION` values against the declared lanes. This keeps hosted and local CI
runtime checks aligned with the same policy surface as the checker.

---

## Rejected Alternatives

- Add a new `.config/tooling/repo/python_runtime.toml`: rejected because it would create another
  policy surface instead of extending the existing portability authority.
- Keep using only `pyproject.toml`: rejected because it cannot express which versions are runtime
  defaults versus portability lanes without relying on prose or operator memory.
- Allow CI matrices to be supersets of the authority lanes: rejected because extra lanes change the
  proof contract and must be governed explicitly.
