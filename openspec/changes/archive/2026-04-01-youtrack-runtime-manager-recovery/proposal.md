# Proposal: YouTrack Runtime Manager Recovery

---

## Why

The local YouTrack tool stack exposed `doctor` and `recover` actions, but the `youtrack` stack was
still wired like a plain Docker Compose surface. `recover` therefore had no canonical runtime
meaning, and the admin-login reset logic lived only in a large script-local implementation.

That mismatch showed up operationally as login drift: the runtime could be reachable while the
canonical `admin` login was not converged, and stack-level commands could not deterministically fix
it. The repo needs one cross-platform runtime-manager path that gates readiness first and then
reuses one package-owned recovery implementation for dry-run and apply flows.

---

## What Changes

In scope:

- Move the YouTrack admin recovery implementation into
  `di_effect_tooling.work_tracking.admin_recovery.api` and keep the outer command surface as a thin
  CLI wrapper.
- Route `scripts.maintenance.services.youtrack_runtime` and the `youtrack` tool-stack `doctor` /
  `recover` actions through one runtime-manager path that gates provider readiness before recovery.
- Update docs, examples, and tests so the canonical local YouTrack admin password contract and
  recovery output path stay consistent across host platforms.

Out of scope:

- Changing the local YouTrack image version beyond the current pinned release.
- Changing the single-master work-tracking provider policy or MCP profile routing.
- Replacing Docker Compose lifecycle actions for `start`, `stop`, `restart`, or `status` with a new
  container orchestration layer.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=local YouTrack doctor and recover actions MUST route through one
  runtime-manager that gates provider/runtime readiness and converges the canonical admin login
  through the package-owned recovery flow; facet:lifecycle=runtime; facet:surface=cli;
  facet:execution=host; facet:consumer=agent,hybrid; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/env/tools/.env.tools.example`
  - `.config/env/tools/README.md`
  - `.config/tooling/repo/tool_stack_registry.toml`
  - `docs/guides/reference/runbook-registry.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/work_tracking/admin_recovery/control.py
    ```

  - `package-owned YouTrack runtime-manager surface`
  - the tracked YouTrack admin recovery surface
  - `tests/unit/di_effect_tooling/test_tool_stacks_cli.py`
  - package-owned YouTrack recovery regression tests under `tests/unit/di_effect_tooling/`
  - `tools/youtrack/README.md`

- Interfaces, migrations, or operational risks:

  - Local YouTrack doctor and recover actions now resolve to the runtime-manager instead of a raw
    Compose launcher.
  - `recover` becomes a real apply path with provider/runtime gating, while `doctor` stays dry-run.
  - Admin recovery mutations still require the canonical password input, but the default wrapper
    path stays Python-only and cross-platform across Windows, macOS, and Linux.
