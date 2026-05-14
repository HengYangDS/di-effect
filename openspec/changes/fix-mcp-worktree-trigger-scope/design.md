# Design: Fix MCP worktree trigger scope

---

## Context

Repo-local MCP config sync has a valid purpose: a task worktree should not point AI clients at a
home-level config or another checkout's runtime root. The unreasonable part was coupling that config
refresh to unconditional MCP venv creation and to checkout-time creation of missing MCP targets.

The repeated failures came from that coupling. A non-MCP task still paid for MCP runtime setup, and
any bootstrap problem blocked the task before its own scope could be edited or tested.

## Approach

- Leave task-worktree post-create config sync enabled, but render it without `--ensure-venv` by
  default. Operators can opt into runtime preparation with `--mcp-ensure-venv`.
- Move post-create execution into concrete responsibility modules: `control_plane.py` owns
  control-plane init and recovery command text, `mcp.py` owns MCP sync arguments, `ide.py` owns
  template application, and `environment.py` owns child environment cleanup. Add a surface
  governance assertion that the real module list matches the registered surface so a future
  generic `commands.py` cannot appear outside review.
- Keep post-checkout convergence best-effort and narrow it to targets that already exist. A missing
  repo-local MCP config is repaired by explicit workspace/task bootstrap, not by every checkout.
- Keep child command environments bound to the target worktree and remove inherited local Python
  bindings plus missing path-valued CA variables.
- Seed the decision-family registry in temporary decision tests so they match production discovery.
- Keep decision history protection strict for version/date/class/authority/impact changes, but let
  evidence-only ledger path repairs pass without a semantic version bump. Decision integrity still
  resolves those references, so stale or missing evidence paths remain blocking.
- Keep universal lockfiles intact, but have the repo-owned pip installer and root launcher host-env
  repair evaluate requirement markers for the active interpreter and write a temporary filtered
  requirements file before invoking pip. This suppresses platform-mismatch warnings such as
  `greenlet` on Darwin `arm64` without changing dependency resolution for other platforms.

## Tradeoffs

- Fresh task worktrees no longer get an MCP venv by default. That is intentional: runnable MCP
  runtime is an explicit operator choice, while config convergence remains automatic.
- Existing repo-local MCP config files are still repaired after checkout, preserving the original
  stale-root protection for users who already opted into those local client configs.
- Evidence-only decision ledger repair is intentionally narrow. It avoids fake semantic bumps for
  code movement, but it does not allow changing the meaning, impact, or ordering of historical
  ledger rows.
- Installer-side marker filtering means pip no longer sees environment-inapplicable lock rows. The
  tradeoff is one temporary file per filtered install, which is removed after the subprocess exits.
  The root launcher duplicates only this bootstrap-safe filtering step because the command-plane
  package may be unavailable at the exact point it needs to repair the host env.
