# Proposal: CLI Cyclopts Governance Help Contract Fix

---

## Why

The governance language Cyclopts migration passed local focused gates but the hosted Python 3.12
portability lane exposed one missed test contract: `test_repo_command_help_delegates_to_package_cli`
still asserted the old `RootIssueCheck` title token for
`repo check governance work-tracking-convergence --help`.

Cyclopts help renders the public command description as the stable user-facing summary. The test
should verify that public help text, not the old declaration title.

## What Changes

In scope:

- Update the repo command help delegation test for
  `repo check governance work-tracking-convergence --help` to assert the Cyclopts public help
  description token.
- Add an OpenSpec runtime-readiness delta making the proof expectation explicit for Cyclopts
  migrated governance language leaves.

Out of scope:

- Additional command migrations.
- Command implementation changes.
- CLI framework policy changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-help-delegation-proof; reuse=extend; change=repo
  command help delegation tests for migrated Cyclopts governance language leaves assert stable
  public help text rather than legacy RootIssueCheck title text; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Tests:

  - `tests/unit/di_effect_cli/test_repo_commands.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
