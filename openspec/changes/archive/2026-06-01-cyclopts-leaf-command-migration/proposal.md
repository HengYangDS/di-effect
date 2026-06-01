# Proposal: cyclopts-leaf-command-migration

## Why

Cyclopts has remained a benchmark-gated candidate without an executable migration path. That keeps
the repository in a planning posture instead of producing proof about adapter shape, help parity,
exit-code behavior, dependency impact, and command-plane binding.

## What Changes

- Add a command-plane `cyclopts_app` binding kind for explicitly governed pilot leaves.
- Migrate one low-risk public leaf command, `di-effect repo branch promotion-policy`, to Cyclopts.
- Promote Cyclopts from a pure candidate to a bounded leaf pilot while keeping global replacement
  benchmark-gated.
- Keep existing Python quality gates runnable when Cyclopts introduces official `docstring-parser`
  alongside pydoclint's parser fork.
- Add tests and policy checks that reject unregistered Cyclopts command spread.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-runtime-boundary; reuse=extend; change=Cyclopts moves
  from candidate-only posture to a machine-checkable bounded leaf pilot while Typer remains the
  active root command-plane framework.

## Impact

- Root command-plane composition remains Typer-backed.
- Cyclopts becomes a real tooling runtime dependency for the pilot command.
- Future Cyclopts migrations must be added through the CLI framework policy pilot list and proven
  through existing CLI inventory, help contract, smoke, completion, and benchmark gates.
- Pydoclint continues to run through the repo-owned wrapper, with compatibility contained to the
  pydoclint runner rather than leaking into global Python startup.
