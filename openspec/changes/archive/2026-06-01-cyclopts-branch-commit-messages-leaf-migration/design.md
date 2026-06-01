# Design: Cyclopts Branch Commit Messages Leaf Migration

---

## Decision

Extend the existing Cyclopts pilot to `repo.branch.commit-messages` as a read-only branch governance
leaf.

## Rationale

- The command validates commit subjects and MR titles but does not mutate refs, branches, or files.
- The command has one domain option, `--range`, so the migration exercises config/env precedence
  without the risk profile of branch promotion or push operations.
- The existing command-plane registry, CLI framework policy, help lock, smoke, and config checks
  already form the correct proof closure for pilot expansion.

## Boundaries

- Typer remains the active root command-plane framework.
- Cyclopts remains a bounded pilot; every `cyclopts_app` command must be declared in
  `.config/tooling/repo/cli_framework.toml`.
- The public invocation remains `di-effect repo branch commit-messages`.
- Config/env defaults for `--range` must pass through `prepare_cyclopts_callback_args` so explicit
  CLI tokens keep precedence.
- Conventional Commit validation rules stay owned by
  `di_effect_tooling.repo.policy.checks.governance.commit_messages`.

## Reuse Decision

reuse=extend: extend the existing Cyclopts leaf-command pilot rather than introducing a new CLI
adapter, new branch-governance command path, or compatibility wrapper.
