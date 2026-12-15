# Agent Entry

di-effect is a dependency-injection container with an effect algebra, and a data-platform kit built
on it. It is one uv workspace of nine Python packages for Python 3.14, the range `>=3.14,<3.15`.

Use the installed ETHOS product. Run `ethos status --json` in the target worktree and follow its
current result; the version-matched guidance it reports under
`governance_context.agent_guidance.path` is the operating contract. OpenSpec owns accepted Change
intent and its task progress. Before changing tracked files, obtain a passing current
`ethos lane prewrite` decision for the exact root and paths. This file grants no mutation authority,
and no host state, projection or visible Work Lane does.

## Map

| Path         | What it holds                                                                                            |
| ------------ | -------------------------------------------------------------------------------------------------------- |
| `packages/`  | The nine packages, each with its manifest and its source under `src/`. [Index](packages/README.md).      |
| `tests/`     | The test tree: `unit`, `integration`, `property`, `services` and `benchmarks`. [Index](tests/README.md). |
| `examples/`  | Runnable examples and the catalog that lists them. [Index](examples/README.md).                          |
| `resources/` | Resource packs with their registry, locks and schemas. [Index](resources/README.md).                     |
| `tools/`     | Compose files and settings for local service stacks. [Index](tools/README.md).                           |
| `docs/`      | Guides, architecture pages and decision records. [Index](docs/README.md).                                |
| `openspec/`  | Accepted requirements under `specs/` and Changes under `changes/`.                                       |
| `.config/`   | Settings: `checks/` for the check tools, `ci/` for the pipelines, `mise/` for the tools and tasks.       |

At the root: `pyproject.toml` declares the workspace and the dependency groups, `uv.lock` locks
them, `noxfile.py` defines the check sessions, and `VERSION` holds the one version.
`.ethos/profile.toml` and `system/surfaces.toml` hold the declarations that ETHOS reads.

## Commands

```bash
mise install --locked   # install the pinned tools: Python, uv, gitleaks, ETHOS
mise run bootstrap      # create .venv from uv.lock
mise run fix            # apply Ruff's safe fixes and format the Python files
mise run check          # Nox sessions lint, imports, deps and tests-3.14
ethos status --json     # the state of the checkout and the next command
```

Run one Nox session with `uv run --frozen python -m nox -s <session>`.
[CONTRIBUTING.md](CONTRIBUTING.md#check-a-change) lists the sessions and what each proves.

## Rules

- **Code.** Follow the conventions in [CONTRIBUTING.md](CONTRIBUTING.md#conventions). They are
  stated there and nowhere else.
- **Intent.** A change in behaviour needs an OpenSpec Change under `openspec/changes/`.
  [`openspec/config.yaml`](openspec/config.yaml) states the rules for its files.
- **Lanes and proof.** ETHOS owns lanes, write admission, hooks, proof and landing. Run
  `ethos status --json` and follow its result. The result names the installed ETHOS guide under
  `governance_context.agent_guidance.path`; read that guide for the rules. This file restates none
  of them and grants no permission to write.
