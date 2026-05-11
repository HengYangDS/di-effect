# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Canonical Host Env Readiness Requires Import-Ready Locked Requirements

Canonical host-env readiness surfaces MUST treat the pixi interpreter and the locked dev
requirements as one readiness boundary for repo command-plane startup.

#### Scenario: env python ensure repairs locked requirements before printing the interpreter

- GIVEN `.pixi/envs/di-effect` exists but does not contain the packages required by the tracked dev
  lock
- WHEN an operator runs `di-effect env python --ensure`
- THEN the command MUST synchronize the locked dev requirements into the canonical pixi env
- AND it MUST update the host-env requirements proof for the current lock and interpreter
- AND it MUST print the canonical interpreter path only after the env is command-plane ready

#### Scenario: root command does not fall back to system Python for a broken pixi env

- GIVEN no explicit `DI_EFFECT_PYTHON` override is set
- AND the canonical pixi host env exists but cannot import the command-plane entrypoint
- WHEN an operator invokes the root `di-effect` command
- THEN the wrapper MUST repair the canonical pixi env from the tracked dev requirements lock
- AND it MUST retry the command-plane entrypoint import under that pixi interpreter
- AND it MUST fail with a clear canonical host-env error if the env remains not import-ready
- AND it MUST NOT silently execute repo command-plane code under system `python3`
