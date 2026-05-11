# Design: Harden host env self-heal

---

## Decision

The canonical root command remains pixi-first. When no explicit `DI_EFFECT_PYTHON` override is set,
the wrapper resolves `.pixi/envs/di-effect`, creates an absent env with `pixi install --locked`, and
uses the tracked `requirements-dev.lock` to repair missing command-plane runtime dependencies before
executing the CLI.

`di-effect env python --ensure` now uses the same readiness level as host-env apply for locked dev
requirements: it may synchronize requirements and update the readiness proof before printing the
interpreter path.

---

## Rationale

Interpreter existence is not enough for this repository because command-plane startup imports
runtime dependencies such as `typing_extensions`, Typer, and the repo packages. Treating a
half-initialized pixi env as ready makes every downstream surface fail differently. The repair must
happen at the host-env boundary so AI Chat, hooks, and new contributors observe one failure mode and
one repair path.

---

## Boundaries

- The wrapper does not fall back to system `python3` for normal command execution.
- The wrapper does not create `.venv`, `var/venvs/dev`, or any uv/Poetry-style alternate authority.
- The Python host-env reconciliation remains responsible for readiness proof materialization.
