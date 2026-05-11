# Agent Entry Points

This root file is a neutral activation entrypoint. It points hosts to tracked repository truth
without making any vendor-specific wrapper root canonical.

## Canonical Surfaces

- Tao source text: [system/tao.md](system/tao.md)
- Core agent workflow rules: [rules/agents/agents.md](rules/agents/agents.md)
- Active repo-wide directives: [rules/agents/directives.md](rules/agents/directives.md)
- Shared and repo-local tracked skills: [skills/README.md](skills/README.md)
- Machine-readable agent manifest: [docs/\_meta/agent_manifest.json](docs/_meta/agent_manifest.json)
- Active directive payload:
  [docs/\_meta/agent_directives/command_plane_convergence.json][ref-1]
- OpenSpec change workflow and lifecycle guidance:
  [openspec/changes/README.md](openspec/changes/README.md)
- MCP runtime and bridge guidance: [tools/mcp/README.md](tools/mcp/README.md)

---

## Operating Rules

- Treat [system/tao.md](system/tao.md) as the source text for judgment,
  compression, boundary, and evidence interpretation.
- Treat official OpenSpec CLI semantics as primary for change lifecycle operations.
- Treat [skills/README.md](skills/README.md) and `skills/<skill>/agents/interface.yaml` as the
  tracked shared skill layer.
- Treat [rules/agents/directives.md](rules/agents/directives.md) and
  `docs/_meta/agent_directives/*.json` as active repo-wide directives; project the active revision
  into `var/tools/control_plane/directive.json` and obey it.
- If a task requires tracked repo changes, create or reuse a linked `task/*` worktree first; keep
  the primary checkout on `dev` as the coordination and integration root.
- Branch roles are part of the repo contract: `task/*` and `integration/*` stay local-only, and
  `submit/*` is the only developer-publishable remote branch.
- Do not suggest or perform remote publication of `task/*` or `integration/*`; for remote review use
  `di-effect repo task-branch export-submit task/<task-id> --push`, and for local closure use
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`.
- Use canonical concrete modules instead of forwarding layers; do not add export-forwarding shells,
  alias shells, or `retired_*` / `deprecated_*` wrappers as caller-preservation shields.
- The only repository-approved compatibility boundary is py36+ support under
  [`packages/di-effect-compat`](packages/di-effect-compat) plus
  [`.config/tooling/repo/py36_compat.toml`](.config/tooling/repo/py36_compat.toml). Do not add any
  other compatibility surfaces, split-authority modules, forwarding wrappers, or temporary exception
  budgets.
- Canonical symbol names are part of the contract. Do not import canonical compat helpers under
  removed aliases such as `MapBackend as PMap`, `map_backend as pmap`, or module aliases that retain
  removed naming.
- Do not add executable-surface alias shells such as `from x import y as main` or `main = run_y`;
  import and call the canonical callable directly.
- Treat [`.githooks/`](.githooks/) with the same boundary and section-layout discipline as
  [`packages/`](packages/); keep `.githooks/**/__init__.py` declaration-only rather than forwarding
  surfaces.
- When shared tooling needs `.githooks` routing, classify paths semantically in shared helpers and
  keep consumer-specific bindings local to the consuming surface.
- Do not treat host-specific wrapper roots as repository truth; they are optional local consumers
  only.
- Keep dynamic routing context in proposal facets rather than in vendor-specific bootstrap files.

[ref-1]: docs/_meta/agent_directives/command_plane_convergence.json
