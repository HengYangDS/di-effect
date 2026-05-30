# MCP (Model Context Protocol)

Purpose: Local MCP servers for SSOT search, runbook lookup, and agent coordination.

---

## OpenSpec Boundary

- Official OpenSpec semantics are CLI-first.
- The official OpenSpec site currently states `No MCP`, so any MCP surface in this repository is
  repo-local rather than an official OpenSpec transport.
- This repository's `openspec` MCP server is a thin local stdio bridge over the CLI.
- Docker packaging provides reproducible runtime for CLI or probe execution; it does not, by itself,
  imply a remote MCP transport.

When documenting or operating OpenSpec here, distinguish these three surfaces explicitly:

1. CLI semantics (`openspec ...`) are the authority.
1. Local stdio MCP bridge delegates to the CLI.
1. Docker packages the runtime used to execute CLI or probe flows.

Repository proof keeps two MCP evidence layers separate:

- actual OpenSpec MCP smoke via
  `di-effect repo openspec check container-mcp-smoke --service openspec`
- diagnostic readiness snapshot via `spec_bridge_status`

---

## Truth Model

- Tracked MCP truth lives under [`.config/tooling/mcp/`](../../.config/tooling/mcp/):

  - [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml):
    capability/provider/profile/gate composition.
  - [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml): concrete server
    identity plus component/export ownership.
  - [`.config/tooling/mcp/targets.toml`](../../.config/tooling/mcp/targets.toml): target-specific
    payload adaptation rules.
  - [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml): runtime defaults,
    smoke/doctor policy, and host launcher normalization policy.

- Packaged component JSON under
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/`][implementation-mcp-pkgdata]
  `mcp*.shared.json` is a tracked generated materialization layer derived from
  [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml) for concrete command
  payloads consumed by render/install flows.
- The base template
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`][config-mcp-base-template]
  remains a tracked template source rather than generated catalog output.
- [example projections in this directory](./) are generated output for human inspection and
  copy/bootstrap use. It is not an authority surface and must not be edited as if it were source.
- Retired combined examples are intentionally removed; profile-level composition truth belongs to
  [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml) plus
  `di-effect workspace mcp explain-profile`, not hand-merged example JSON.

---

## Layout

- Template config (placeholders for repo root + Python). Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`][config-mcp-base-template].
- Generated shared overlay config for common tools. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`][config-mcp-shared-overlay].
- Generated docs segment overlay. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`][config-mcp-docs-overlay].
- Generated memory-base segment overlay. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`][config-mcp-memory-base-overlay].
- Generated memory segment overlay. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`][config-mcp-memory-overlay].
- Generated skills segment overlay. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`][config-mcp-skills-overlay].
- Generated GitLab-first shared overlay profile. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`][config-mcp-gitlab-overlay].
- Generated data-platform shared overlay profile. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`][config-mcp-data-platform-overlay].
- Generated MCP JSON examples (derived from packaged MCP materializations via sync script). Path
  pattern: `tools/mcp/mcp*.example.json` (see [tools/mcp/](./)).
- Default MCP runtime requirements and host launcher policy. Path:
  [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml`][config-mcp-runtime-defaults].
- Repo overrides (server names, repo package list, runtime policy deltas). Path:
  [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml).
- MCP assembly SSOT (capabilities/providers/components/profiles/gates). Path:
  [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml).
- MCP component/export catalog SSOT. Path:
  [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml).
- MCP target adaptation SSOT. Path:
  [`.config/tooling/mcp/targets.toml`](../../.config/tooling/mcp/targets.toml).
- MCP runtime + servers live under
  [`packages/di-effect-tooling/src/di_effect_tooling/mcp/`][implementation-mcp-runtime].
- Native spec toolchain MCP server: `openspec` (`openspec`, `spec_bridge_status`,
  `spec_toolchain_probe`).

---

## Notes

- Runtime state belongs under `var/tools/mcp/`.
- `memory-local` defaults `MEMORY_DB_PATH` to `var/tools/mcp/memory/memory.db` when no environment
  override is provided.
- `local-skills` uses `SKILLS_DIR`; default render target is `<repo>/skills`.
- Repo-local MCP truth is neutral first: `var/tools/mcp/agentic/mcp.json` is the cross-client
  projection any agentic IDE or CLI can consume. Compatibility projections for known hosts live at
  `.ai/mcp/mcp.json` and `.junie/mcp/mcp.json`; extra host targets can be added with
  `DI_EFFECT_REPO_LOCAL_MCP_TARGETS`. These files are maintained via
  [`packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/projections/local_clients.py`][implementation-mcp-local-clients]
  or `di-effect workspace mcp sync-local-clients`.
- Kernel convergence has three runtime proofs, independent of any specific IDE: the repo-local MCP
  projection must point at the active checkout, the selected agent heartbeat must be current and not
  lagging on unread coordination events, and live MCP server processes must have booted from the
  current checkout HEAD.
- Cross-agent coordination uses the durable Chronicle stream at `var/system/chronicle.jsonl` as the
  event bus. A separate live message bus is intentionally not authoritative because it cannot
  recover offline agents, restarted IDE chats, or CLI-only sessions. `control_plane_sync_state`
  exposes the stream cursor and replacement payload; `control_plane_observe` acknowledges the
  cursor.
- Read-only surfaces may refresh presence so peers can see that the session is alive, but they must
  not advance `observed_event_id` or clear unread coordination focus. Only `control_plane_observe`
  and the explicit observation/ack flows acknowledge control-plane events.
- The `di-effect-control-plane` MCP bridge is kernel-convergence aware: `control_plane_status`,
  `control_plane_doctor`, and `control_plane_focus` project structured `convergence`, `awareness`,
  and `warnings` fields to the MCP payload top level so host clients do not need to scrape board
  text for coordination truth.
- Use `control_plane_pulse` to refresh the current agent heartbeat and fetch a structured post-pulse
  status snapshot when the session has gone stale but does not need to acknowledge unread
  coordination state yet.
- Use `control_plane_observe` to acknowledge the latest control-plane state from the active worktree
  and refresh the current agent heartbeat before mutating work. This is the MCP-native recovery path
  for lagging or blind sessions.
- CLI mutation gates now distinguish real current-heartbeat freshness from projected observation
  scope: missing/stale local heartbeats are treated as unsafe mutation state even when a projected
  agent view could otherwise look current.
- Mutating `di-effect-control-plane` MCP tools fail closed on unsafe kernel-convergence state. In
  particular, `control_plane_task_add`, `control_plane_task_update`, `control_plane_note`,
  `control_plane_focus(lease=true)`, `control_plane_lease_acquire`, `control_plane_lease_release`,
  `control_plane_commit_execute`, and `control_plane_autopilot` block when the selected agent
  heartbeat is missing/stale, the agent is lagging on unread coordination updates, repo-local MCP
  projection is unsafe, a peer checkout HEAD is stale, or a live MCP server process trails the
  current checkout HEAD. Blocked calls return machine-readable `blocked`, `blocking_reasons`, and
  `remediation` fields.
- Successful mutating MCP tools immediately attach a post-mutation `sync_state`, `sync_poll`,
  `sync_token`, and `event_stream` cursor so host agents can replace stale memory without guessing
  or scraping text output.
- The promoted `event_stream` is the bus descriptor, not a secondary transport: `role=event-bus` and
  `delivery=poll-cursor` mean clients poll `control_plane_sync_state` and acknowledge only with
  `control_plane_observe`. The descriptor shape comes from
  `di_effect_core.events.stream.descriptor.EventStreamDescriptor`, while this MCP bridge only
  supplies the control-plane stream constants.
- MCP server runtime state is recorded under the neutral control-plane runtime directory, not under
  any host-specific root. Dead process sidecars remain diagnostic history; only stale runtime
  records whose process is still alive block new mutations.
- Direct CLI machine-readable mutation surfaces now mirror that contract where applicable:
  `di-effect control-plane focus --json --lease` and `di-effect control-plane commit --json` emit
  structured `blocked`, `blocking_reasons`, `remediation`, `awareness`, and convergence/execution
  context instead of falling back to stderr-only observation errors.
- `control_plane_note` now accepts `kind`, `related_task_ids`, and `refs` so local agentic sessions
  can write the same coordination context that the CLI note command already understands, instead of
  dropping task links and repo references at the MCP boundary.
- `di-effect repo task-worktree create <task-id>` now syncs neutral and compatibility repo-local
  project configs during post-create bootstrap so a fresh task worktree does not silently fall back
  to stale home config paths or another checkout's runtime root. This default sync is
  configuration-only; use `--mcp-ensure-venv` when the task also needs an immediately runnable MCP
  venv.
- Repo-local rendering applies tracked target rules after SSOT profile composition: `memory` is
  replaced with the stdio-safe fallback while `desktop-commander` remains present for the
  local-client target family.
- Host-local MCP projections normalize launcher commands for the current platform: Windows uses
  `.cmd` wrappers for npm-style launchers such as `npx`, while POSIX hosts emit the bare launcher
  name. The managed launcher set and wrapper suffix policy come from
  [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml), not from Python-only
  constants.
- `di-effect workspace mcp sync-local-clients` applies the same tracked target rules when writing
  repo-local compatibility MCP config files.
- Refresh generated packaged MCP component overlays with `di-effect workspace mcp sync-pkgdata`.
- Refresh generated example projections with `di-effect workspace mcp sync-examples`.
- Canonical operator surfaces:

  - inspect the selected profile plan:
    `di-effect workspace mcp explain-profile --profile agentic-memory`
  - construct a reviewable profile payload without syncing client config:
    `di-effect workspace mcp construct-profile --profile agentic-memory --target repo-local --output
    var/artifacts/mcp/agentic-memory.repo-local.mcp.json`
  - sync managed repo-local MCP configs:
    `di-effect workspace mcp sync-local-clients --profile agentic-memory`
  - sync configs and prepare the managed MCP venv:
    `di-effect workspace mcp sync-local-clients --profile agentic-memory --ensure-venv`
  - restrict sync to one repo-local compatibility projection: add `--target .ai/mcp/mcp.json` or
    `--target .junie/mcp/mcp.json`
  - validate rendered configs and environment:
    `di-effect repo check mcp render --profile agentic-memory`
  - validate OpenSpec service proof:
    `di-effect repo check mcp service-evidence --service openspec --any-age`
  - smoke the OpenSpec MCP bridge:
    `di-effect repo openspec check container-mcp-smoke --service openspec`

- MCP render validation is worktree-first: repo-local neutral and compatibility configs stay
  required, while host-home fallback client configs remain outside repository truth.
- OpenSpec MCP smoke is stdio-only. URL-backed remote MCP entries are outside this repository's
  local smoke contract.
- Direct MCP env knobs belong in the tracked tools env SSOT
  [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) and the local
  override workflow documented in
  [`.config/env/tools/README.md`](../../.config/env/tools/README.md), not in hand-edited example
  JSON.
- Create a local venv and sync repo-local client projections:
  `di-effect workspace mcp sync-local-clients --ensure-venv`.
- Validate OpenSpec MCP bridge execution:
  `di-effect repo openspec check container-mcp-smoke --service openspec`.
- The repository OpenSpec smoke probe is configured to execute a real `openspec list --json` tool
  call through MCP rather than only bridge-status metadata.
- Preflight diagnostics for rendered runtime, executable, and repo-local projection shape:
  `di-effect repo check mcp render --profile agentic-memory`.
- Work-tracking runtime truth for the policy-default `control_plane` provider:
  `di-effect repo check runtime work-tracking provider-status --provider control_plane
  --require-runtime --json-output`.
- Assembly schema, profile composition, and rendered payload integrity validator:
  `di-effect repo check mcp render --profile agentic-memory`.

[config-mcp-base-template]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json
[config-mcp-data-platform-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json
[config-mcp-docs-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json
[config-mcp-gitlab-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json
[config-mcp-memory-base-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json
[config-mcp-memory-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json
[config-mcp-runtime-defaults]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/runtime.toml
[config-mcp-shared-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json
[config-mcp-skills-overlay]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json
[implementation-mcp-local-clients]: ../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/projections/local_clients.py
[implementation-mcp-pkgdata]: ../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/
[implementation-mcp-runtime]: ../../packages/di-effect-tooling/src/di_effect_tooling/mcp/
