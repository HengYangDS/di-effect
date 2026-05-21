# Repo Infrastructure Reference

---

## Contents

- [Surface Map](#surface-map)
- [Owner And Projection Rules](#owner-and-projection-rules)
- [Validation Matrix](#validation-matrix)
- [Stop Checks](#stop-checks)

---

## Surface Map

Use this matrix to classify repo infrastructure changes before editing.

| Surface                        | Primary owner                                                    | Projection or consumer                                             | Neighbor skill                                     |
| ------------------------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------ | -------------------------------------------------- |
| Root layout and allowlist      | `.config/tooling/repo/repo_root_layout.toml`                     | repo root files and directories                                    | `$di-effect-knowledge-surface-governance` for docs |
| CI templates                   | `.config/ci/*.template` and `.config/ci/*.yml` local templates   | `.github/workflows/ci.yml`, `.gitlab-ci.yml`                       | `$di-effect-ci-runtime-parity-diagnosis` for drift |
| Git hooks and pre-commit       | `.githooks/`, `.pre-commit-config.yaml`, `.pre-commit-fast.yaml` | local Git hook installation                                        | `$di-effect-quality-gate-triage` for gate failures |
| Python module layout policy    | repo module-layout package, schema, checker, and normalizer      | generated registry views and command registry                      | `$di-effect-code-change-implementation` for code   |
| Runtime bootstrap              | `repo_path_bootstrap.py`, `sitecustomize.py`, `di-effect`        | command-plane startup, tests, CI bootstrap                         | `$di-effect-ci-runtime-parity-diagnosis` for CI    |
| Tool and environment manifests | `pyproject.toml`, `pixi.toml`, `pixi.lock`, `tox.ini`            | local toolchain, CI toolchain, package metadata                    | `$di-effect-quality-gate-triage` for validation    |
| Host wrapper roots             | tracked templates or canonical docs under `.config/`, `rules/`   | `.aiassistant/`, `.github/`, `.gitlab/`, local IDE/client material | more specific host or CI skill when one owns issue |
| Kernel and resources           | `system/`, `resources/`                                          | generated schemas, runtime facts, policy consumers                 | `$di-effect-knowledge-surface-governance` for docs |

## Owner And Projection Rules

- Edit the owner first. A projection may be changed directly only when it is the owner or when the
  same slice also updates and validates the owner surface.
- Do not make wrapper roots canonical. `.aiassistant/`, `.github/`, `.gitlab/`, and IDE-local
  consumers are tracked surfaces only when the repo intentionally publishes them as projections or
  review metadata.
- Keep generated CI projections synchronized with `.config/ci/` through
  `di-effect ci templates sync --target github,gitlab --check --require-present`.
- Treat root config files as executable policy. A root file can be thin, but it is not casual
  documentation once tools discover it by fixed path.
- Keep module-layout policy as one bundle: docs, schema, normalizer, checker, command registry,
  tests, and activation guidance must not drift independently.
- Do not add new top-level roots for temporary campaigns, local tool state, or generated output. Use
  the existing owner surface or `var/` artifact taxonomy.
- If the change is mostly package implementation, docs, OpenSpec, MCP, quality-gate, or CI runtime
  drift, make the narrower skill primary and keep this skill as baseline governance support.

## Validation Matrix

Choose the smallest validation set that proves the changed owner and its projections.

| Change scope                         | Minimum validation                                                                                              |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| Root layout allowlist or new root    | `di-effect repo check layout repo-root` + `di-effect control-plane check skill-activation --working-tree-scope` |
| CI templates or hosted projections   | `di-effect ci templates sync --target github,gitlab --check --require-present` + relevant emulator check        |
| Git hooks or pre-commit policy       | file-scoped pre-commit or the touched `di-effect repo check ...` command + fast policy when reachable           |
| Module-layout governance             | `di-effect repo normalize module-layout --all` + full module-layout, governed-python, python-blank-lines        |
| Root Python bootstrap                | command `--help` smoke for impacted public commands + changed tests or CI runtime parity proof                  |
| Tool/env manifests                   | lock or manifest-specific check + smallest affected quality gate                                                |
| `system/` or `resources/` governance | schema/artifact check for the touched registry + fast policy when reachable                                     |
| Skill routing or wrapper entrypoints | `di-effect control-plane check skill-activation --working-tree-scope` + backend contract when relevant          |

## Stop Checks

- Stop if the owner surface is unknown. Find the owner before editing a projection.
- Stop if validation would require a broad full policy run before the first failing gate is
  classified. Use `$di-effect-quality-gate-triage` for gate selection.
- Stop if a CI failure is runner-specific, remote-only, or emulator-only. Use
  `$di-effect-ci-runtime-parity-diagnosis` as primary.
- Stop if the proposed fix creates a compatibility wrapper, alias shell, or retired/deprecated
  forwarding surface. This repository removes stale authority instead of preserving it.
