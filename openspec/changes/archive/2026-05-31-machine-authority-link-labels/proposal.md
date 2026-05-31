# Proposal: Machine Authority Link Labels

---

## Why

The repository already rejects generic Markdown labels such as `source` and enforces canonical
authority labels for active agent and rules surfaces. The remaining weak point is the machine
metadata targets used by those surfaces: `docs/_meta/agent_manifest.json` and the active directive
payload can still be linked with raw path text.

That is a small but real authority leak. A reader sees a file path instead of the role the file
plays, and a future edit can reintroduce path-shaped labels even though the visible contract should
say "agent manifest" or "command-plane directive JSON".

## What Changes

In scope:

- Add canonical visible labels for the tracked agent manifest and active command-plane directive
  payload to the native Markdown policy.
- Replace raw path labels for those targets in active agent/rules entrypoints.
- Add tests proving the default policy includes those machine-authority targets and the shared
  reference-label runtime rejects raw path labels for them.
- Add an OpenSpec delta for active machine-authority link labels.

Out of scope:

- Broad docs-wide canonical label migration.
- New guide-local Markdown parsing.
- Changing archive behavior for historical `[source]` records.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=machine-authority-link-labels; reuse=extend; change=active
  agent/rules surfaces must use semantic role labels for configured machine-readable authority
  targets rather than raw JSON path labels.

## Impact

- Affected policy:

  - `.config/tooling/repo/doc_native_markdown.toml`

- Affected docs:

  - `AGENTS.md`
  - `rules/README.md`

- Affected tests:

  - `tests/unit/di_effect_tooling/test_doc_native_markdown_policy.py`
  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide.py`
