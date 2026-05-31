# Git Hooks

This directory contains the tracked Git hook entrypoints and the private packages that own them. Git
executes the extensionless files at the top level. Each file stays thin: import one canonical
entrypoint, run it, exit.

---

## Layout

### Public Surface

Keep two facts straight:

1. Git runs `.githooks/<hook-name>`.
1. Operators only touch one public switch: `DI_EFFECT_HOOKS`.

Treat `DI_EFFECT_HOOKS` as a comma- or semicolon-separated `key=value` map:

```text
DI_EFFECT_HOOKS='runtime=docker,commit=full-root,push=strict'
```

That is the full public operator surface. Hook behavior is not controlled by a second pile of env
vars.

### Hook Map

- [`prepare-commit-msg`](./prepare-commit-msg) ->
  [`.githooks/_prepare_commit_msg`](./_prepare_commit_msg/): block commit-time mutation in the wrong
  worktree context.
- [`commit-msg`](./commit-msg) -> [`.githooks/_commit_msg`](./_commit_msg/): enforce commit subject
  policy.
- [`pre-commit`](./pre-commit) -> [`.githooks/_pre_commit`](./_pre_commit/): run stage-scoped
  checks, root-artifact convergence, and fast/full proof.
- [`pre-push`](./pre-push) -> [`.githooks/_pre_push`](./_pre_push/): enforce branch publication
  policy, push proof, and CI-template validation.
- [`post-checkout`](./post-checkout) -> [`.githooks/_post_checkout`](./_post_checkout/) plus
  [`.githooks/_hook/worktree`](./_hook/worktree/): refresh primary-worktree convergence and repair
  existing repo-local MCP state.
- [`post-merge`](./post-merge) and [`post-rewrite`](./post-rewrite) ->
  [`.githooks/_branch_cleanup`](./_branch_cleanup/) plus [`branch_cleanup.py`][ref-1]: clean up
  merged local branches.

Default pre-commit execution uses [`.pre-commit-fast.yaml`](../.pre-commit-fast.yaml). The full lane
uses [`.pre-commit-config.yaml`](../.pre-commit-config.yaml).

### Ownership

- `.githooks/<hook-name>` is the only public executable surface Git invokes directly.
- Each top-level hook runs the shared Python 3.12 runtime-floor guard before importing repo hook
  modules. If the caller's `python` is stale, the guard re-execs into the canonical host env or
  fails with `di-effect env python --ensure` guidance.
- Each hook family owns one private package: [`.githooks/_branch_cleanup`](./_branch_cleanup/),
  [`.githooks/_commit_msg`](./_commit_msg/), [`.githooks/_post_checkout`](./_post_checkout/),
  [`.githooks/_pre_commit`](./_pre_commit/), [`.githooks/_pre_push`](./_pre_push/), and
  [`.githooks/_prepare_commit_msg`](./_prepare_commit_msg/).
- Cross-hook sharing moves into [`.githooks/_hook/`](./_hook/) only after at least two hook families
  need it.
- Reusable repo automation belongs behind `di-effect ...` in [`packages/`](../packages/README.md),
  not in ad hoc hook-only helpers.

---

## Authoring Rules

### Operator Contract

`DI_EFFECT_HOOKS` stays at three public keys because there are only three independent operator
decisions: execution backend, pre-commit proof depth, and pre-push proof depth.

| Key       | Values                                                     | Default    | Read By    |
| --------- | ---------------------------------------------------------- | ---------- | ---------- |
| `runtime` | `auto`, `host`, `docker`                                   | `auto`     | All hooks  |
| `commit`  | `fast`, `full`, `full-root`                                | `fast`     | pre-commit |
| `push`    | `standard`, `hardened`, `strict`, `<proof>/branch`, `skip` | `standard` | pre-push   |

- `push=<proof>` is the normal pre-push lane.
- `push=<proof>/branch` keeps the selected proof depth and only bypasses restricted branch
  publication policy.
- `push=skip` is the full emergency skip.
- Unknown keys are ignored.

Keep push escape inside `push`. That avoids contradictory combinations such as "strict proof plus
full bypass" on the public surface.

Examples:

```bash
DI_EFFECT_HOOKS='runtime=docker' git commit
DI_EFFECT_HOOKS='commit=full-root' git commit
DI_EFFECT_HOOKS='push=strict' git push
DI_EFFECT_HOOKS='push=strict/branch' git push
DI_EFFECT_HOOKS='push=skip' git push
```

### Non-Public Policy

- Semantic routing, timing budgets, retry counts, heartbeats, locks, and budget numbers are hook
  policy, not operator knobs.
- Internal bridge variables such as `DI_EFFECT_PRIMARY_WORKTREE_AUTOFIX_ACTIVE` and
  `DI_EFFECT_MCP_EVENT_LOG_PATH` are runtime plumbing, not public switches.

### Boundary Rules

- Top-level extensionless files stay as direct entrypoint files.
- `.githooks/**/__init__.py` stays declaration-only.
- Do not add extra indirection modules or top-level `.githooks/*.py` helpers.
- Merged-branch cleanup lives on `di-effect repo workspace clean-branches`.
- Docker image hygiene lives on `di-effect repo autonomy images --mode prune`.

### Validation

After hook code changes:

```bash
di-effect repo check layout githooks
di-effect repo check quality ruff check .githooks
di-effect repo check quality ruff format --check .githooks
```

After Markdown changes in this file:

```bash
di-effect docs format markdown .githooks/README.md
di-effect docs check content doc-format .githooks/README.md
di-effect docs check quality markdown-lint .githooks/README.md
```

---

## References

- Section governance config: [section-governance]
- Execution boundary config: [execution-boundary]
- Proof-lane behavior spec: [proof-lane-execution]
- Layout classifier: [githook-layout]
- Layout policy check: [githook-policy-check]

[execution-boundary]: ../.config/tooling/repo/execution_boundary.toml
[githook-layout]: ../packages/di-effect-tooling/src/di_effect_tooling/repo/layout/githooks.py
[githook-policy-check]: ../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/
[proof-lane-execution]: ../openspec/specs/proof-lane-execution/spec.md
[ref-1]: ../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/branch_cleanup.py
[section-governance]: ../.config/tooling/repo/section_governance.toml
