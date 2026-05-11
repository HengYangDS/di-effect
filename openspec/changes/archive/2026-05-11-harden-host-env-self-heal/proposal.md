# Proposal: Harden host env self-heal

---

## Why

The canonical pixi host env can exist while still missing the repo locked dev requirements. In that
state the root `di-effect` command may enter a half-initialized interpreter and fail before host-env
doctor or repair commands can explain the problem.

This change makes host-env ensure semantics match operator expectations: a successful ensure path
must leave the canonical interpreter import-ready for repo command-plane startup, not merely present
on disk.

---

## What Changes

In scope:

- make `di-effect env python --ensure` synchronize the locked dev requirements proof before printing
  the canonical interpreter path
- make the root `di-effect` wrapper bootstrap the canonical pixi env and replay the tracked dev lock
  when the command-plane entrypoint is not import-ready
- remove the system-`python3` fallback for normal root command execution when the canonical pixi env
  is broken
- update docs and tests so the ensure contract no longer advertises interpreter-only readiness

Out of scope:

- changing the host-env authority away from pixi
- adding a second virtualenv or compatibility bootstrap surface
- publishing task or integration branches remotely

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=canonical host-env ensure surfaces MUST repair or report missing
  locked dev requirements before reporting the host env as ready; subject=host-env-bootstrap;
  reuse=extend; facet:lifecycle=runtime,validation; facet:surface=cli,docs; facet:execution=host;
  facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - [`di-effect`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/reconciliation.py`][ref-2]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py`][ref-3]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py`][ref-4]
  - [`packages/di-effect-cli/src/di_effect_cli/doctor/commands/bootstrap.py`][ref-5]
  - [`tests/unit/di_effect_tooling/test_env_management.py`][ref-6]
  - [`tests/unit/di_effect_tooling/repo/test_env_command_surfaces.py`][ref-7]
  - [`tests/unit/di_effect_cli/test_doctor_commands.py`][ref-8]

- Operational risk:

  - first command execution from a bare or drifted checkout may perform a locked dev requirements
    install; this is intentional and keeps the canonical pixi env as the only host authority

[ref-1]: ../../../di-effect
[ref-2]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/reconciliation.py
[ref-3]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py
[ref-4]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py
[ref-5]: ../../../packages/di-effect-cli/src/di_effect_cli/doctor/commands/bootstrap.py
[ref-6]: ../../../tests/unit/di_effect_tooling/test_env_management.py
[ref-7]: ../../../tests/unit/di_effect_tooling/repo/test_env_command_surfaces.py
[ref-8]: ../../../tests/unit/di_effect_cli/test_doctor_commands.py
