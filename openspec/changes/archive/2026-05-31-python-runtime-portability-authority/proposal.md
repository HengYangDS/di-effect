# Proposal: Python Runtime Portability Authority

---

## Why

Python 3.12 is the active runtime floor and default development runtime, while Python 3.13 and
Python 3.14 are portability proof lanes. The repository already projects that shape into
`pyproject.toml` and CI templates, but the runtime epoch meaning is still mostly implicit and can
drift between package metadata, CI matrices, and portability authority policy.

This change makes the Python runtime epoch and portability lanes machine-readable in the existing
Python portability authority policy, then makes CI runtime policy prove that every projection still
matches that authority.

---

## What Changes

In scope:

- Add a governed runtime epoch section to `.config/tooling/repo/python_portability_authority.toml`.
- Parse and expose the runtime floor, default runtime, portability lanes, and tool target keys from
  the existing Python portability authority policy loader.
- Extend CI runtime policy checks so `pyproject.toml`, hosted CI, generated CI projections, and
  local emulator matrices match the declared runtime epoch.
- Update the CI runtime helper so default runtime assertions read the runtime authority instead of
  relying on ad hoc parsing of the package projection.
- Add focused tests and OpenSpec deltas that block default/runtime floor drift and matrix-lane
  regressions.

Out of scope:

- Changing the active Python version set.
- Migrating dependency optionality, CLI framework ownership, or package topology.
- Adding runtime-floor compatibility surfaces, forwarding wrappers, or retired alias preservation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=python-runtime-portability-authority; reuse=extend; change=runtime
  readiness must prove Python 3.12 runtime floor/default and Python 3.12-3.14 portability lanes from
  the portability authority policy across package and CI projections.
- `proof-lane-execution`: subject=python-portability-lane-authority; reuse=extend; change=hosted and
  local portability matrices must match the authority-declared lanes exactly.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/python_portability_authority.toml`
  - `.config/ci/scripts/check_python_runtime.sh`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/capability_authority_policy.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

  - `tests/unit/di_effect_tooling/test_python_portability_authority_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_python_runtime_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`

- Interfaces, migrations, or operational risks:

  - `di-effect repo check config ci-runtime-policy` becomes stricter: changing Python runtime
    defaults, package policy, or matrix lanes now requires updating the runtime authority and its
    projections coherently.
  - The active runtime remains Python 3.12; Python 3.13 and Python 3.14 remain proof lanes only.
