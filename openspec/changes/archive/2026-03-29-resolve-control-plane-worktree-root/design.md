# Design: Resolve control-plane worktree root from the current checkout

______________________________________________________________________

## Context

The control-plane runtime had one bad default: it derived repository state from the installed
package location even when the operator launched the command from an isolated `git worktree`.
That made task file discovery, branch context, and `var/tools/agents/` state drift back to the
canonical checkout instead of the active checkout that the operator intended to use.

The repository already has one stronger first-principles rule for local tooling: repo-owned state
must follow the checkout that the command is actually operating on. Installed-package paths are a
fallback, not authority, when a recognizable checkout is available.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- prefer the current checkout root when control-plane commands run inside a recognizable repo
  checkout
- keep default `var/tools/agents/` paths aligned with that resolved checkout root
- preserve existing fallback behavior when commands run outside a recognizable checkout
- reuse the shared repo-root helper so control-plane-adjacent commands follow one root rule

**Non-Goals:**

- redesigning every repo tool to ignore installed-package fallbacks
- changing claim semantics, branch strategies, or task ownership rules
- changing `AGENTS_DIR` override precedence when an explicit override is supplied

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec validate --changes`

- Repo-local runtime surfaces:

  - `di_effect_tooling.repo.root`
  - `di_effect_cli.agents.io.paths`

- Rejected alternative:

  - deriving control-plane state only from the installed package path, because worktree execution
    must bind to the active checkout rather than to wherever Python imported the package from

______________________________________________________________________

## Decisions

- Decision: current checkout root wins when it looks like a real repo checkout.

  - Rationale: the operator's working checkout is the runtime authority for repo state.

- Decision: installed-package root remains the fallback outside a recognizable checkout.

  - Rationale: non-checkout invocation still needs stable legacy behavior.

- Decision: shared repo-root resolution and control-plane path defaults must agree.

  - Rationale: letting each layer choose a different root recreates split-brain state.

______________________________________________________________________

## Risks / Trade-offs

- Risk: some non-checkout automation may rely on the old installed-package default.

  - Mitigation: retain fallback behavior when checkout markers are absent.

- Risk: different worktrees could now write separate control-plane state trees.

  - Mitigation: that separation is intentional and matches checkout-local execution semantics.

- Risk: root detection could treat an arbitrary directory as a repo checkout.

  - Mitigation: require concrete checkout markers such as `.git`, `pyproject.toml`, `packages/`,
    and `.config/tooling/`.

______________________________________________________________________

## Migration Plan

- update the shared repo-root helper to prefer the current checkout when it is recognizable
- align control-plane path defaults with that shared helper
- add regression coverage for nested worktree execution and non-checkout fallback
