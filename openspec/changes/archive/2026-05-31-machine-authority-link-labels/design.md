# Design: Machine Authority Link Labels

---

## Decision

Reuse the existing native Markdown reference-label runtime as the enforcement mechanism. The
authority chain stays:

```text
doc_native_markdown.toml -> shared reference-label runtime -> control-plane guide check/docs check
```

No new checker is added. The policy gains two canonical machine-authority targets:

- `docs/_meta/agent_manifest.json` -> `agent manifest`
- `docs/_meta/agent_directives/command_plane_convergence.json` -> `command-plane directive JSON`

The active entrypoints then link those targets through role labels instead of raw paths.

## Boundary

This batch intentionally does not expand canonical target-label enforcement to all docs. A broad
audit shows hundreds of existing docs links where target-specific local labels such as `RUN-01`,
`ADR`, or path-shaped inventory labels would need a separate migration. Pulling that into this task
would turn a rules/host-projection closure into a docs-wide rewrite.

The closure predicate here is narrower and stronger: active agent/rules entrypoints cannot regress
to raw machine-authority path labels.
