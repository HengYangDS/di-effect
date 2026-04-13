# Design: Stabilize Hook Tool Env Loading

______________________________________________________________________

## Context

The repository already treats `.config/env/tools/.env.tools.local` and
`.config/env/tools/.env.tools.example` as the canonical tracked/default source for tool
runtime values. Git hooks reuse shared tool-stack path constants, but they still invoke
`docker compose` without the canonical tools env file, so compose variable interpolation
breaks when tracked autonomy keys are not present in the process environment.

Hooks run before any packaging bootstrap can be assumed, which is why `.githooks/`
already carries a small dynamic-import bridge for tool-stack constants. The env-loading
fix needs the same style of bridge instead of a second shell fallback path.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Reuse the existing repository env resolver instead of duplicating tracked default literals in hooks.
- Make `pre-commit` and `pre-push` compose commands deterministic across `ps`, `up`, and `exec`.
- Preserve `.env.tools.local` as the highest-priority tracked override and `.env.tools.example` as the tracked fallback.

**Non-Goals:**

- Reworking host-mode hook execution.
- Changing compose service definitions or renaming autonomy env keys.
- Introducing a hook-specific env registry outside the existing repo env helpers.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.env.resolve_tools_env_file` and `load_env_file`
  - a hook-local dynamic-import bridge so hooks can consume repo helpers before package installation assumptions

- Rejected parallel workflow:

  - shell-side fallback literals or `${VAR:-default}` compose defaults, because they would recreate a second tracked default source outside `.env.tools.example`

______________________________________________________________________

## Decisions

- Add `.githooks/_repo_env.py` as the hook-local bridge that dynamically loads the canonical repo env helpers by path with conservative fallbacks.
- Extend the hook compose command builder to append `--env-file <resolved-path>` whenever the canonical tools env file resolves.
- Reuse the same resolved path for setup hints so operator guidance matches runtime behavior.
- Keep the change scoped to hook startup; quality proof remains targeted unit tests plus the normal OpenSpec validation flow.

______________________________________________________________________

## Risks / Trade-offs

- Dynamic imports can drift from the repo helper module path: mitigate by mirroring the existing `_tool_stack_defaults.py` pattern and keeping tests on the resolved path behavior.
- Compose behavior depends on argument ordering: mitigate by adding the env file in the shared compose base command instead of per-call string concatenation.

______________________________________________________________________

## Migration Plan

- Add the hook-local env bridge.
- Update `pre-commit` and `pre-push` to resolve and pass the canonical tools env file.
- Add or update unit tests for compose command construction.
- Validate the targeted hook tests and the affected OpenSpec checks.

______________________________________________________________________

## Open Questions

- None.
