# Proposal: Rules Reference Key Taxonomy

---

## Why

The previous rules link pass removed mechanical `[ref-N]` keys from active agent, rules, and skill
entrypoint surfaces. It still leaves one weaker shape: any non-`ref-N` key passes, including a bare
key such as `[policy]` that does not identify which policy it points to.

Active rule links should be predictable by construction: reference keys should start with a stable
role prefix and name the target meaning.

---

## What Changes

In scope:

- Add `semantic_definition_label_prefixes` to the existing native Markdown policy.
- Require scoped active reference keys to use `<prefix>-<meaning>`.
- Rename the remaining bare active key `[policy]` to `[policy-agent-guide-contract]`.

Out of scope:

- Expanding the scoped rule to all Markdown documents.
- Renaming rule files or changing link targets.
- Adding a separate rules-link registry.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-link-semantics; reuse=extend; change=active
  agent/rules/skill entrypoint reference keys must use configured prefix-qualified semantic labels,
  not merely avoid `[ref-N]`.

---

## Impact

- Affected policy/code/tests:

  - `.config/tooling/repo/doc_native_markdown.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/markdown/reference_labels.py`
  - shared docs reference-label validation runtime
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/native_markdown.py`
  - focused unit tests for Markdown reference-label policy and guide checks

- Affected docs:
- [rules/guidelines/README.md](../../../../rules/guidelines/README.md)
- Risks:

  - The prefix taxonomy must match the active link families already present in `AGENTS.md`,
    `rules/**/*.md`, and `skills/README.md`.
