# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve their repository root from the current checkout when they
run inside a recognizable repo checkout, even if the Python package was loaded from a different
installed checkout. Default control-plane state paths under `var/tools/agents/` MUST follow the
same resolved checkout root.

#### Scenario: isolated worktree command prefers the current checkout root

- GIVEN an operator runs `python -m di_effect_cli.agents.cli ...` from a nested directory inside
  an isolated `git worktree`
- AND the loaded `di_effect_cli` package may live under a different canonical checkout
- WHEN the control-plane resolves its repo root and default state paths
- THEN it MUST use the current checkout root discovered from the command's working directory
- AND the default control-plane state paths MUST live under that checkout's `var/tools/agents/`

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its repo root
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior
