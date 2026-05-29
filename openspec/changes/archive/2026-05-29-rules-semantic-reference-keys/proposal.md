# Proposal: Rules Semantic Reference Keys

---

## Why

The rules tree now has closed classification and a governed guidelines taxonomy, but several active
entrypoint and rules documents still use mechanical Markdown reference keys such as `[ref-1]`. The
visible link text may be meaningful, yet the definition key itself carries no role, so editing or
reviewing links requires local counting instead of semantic lookup.

This is a small but real elegance gap: link keys in active rules surfaces should explain whether
they point to an authority, runbook, registry, config, example, or skill.

---

## What Changes

In scope:

- Extend the existing native Markdown link-label policy with scoped generic reference-key patterns.
- Make the shared reference-label scanner report generic reference keys only for configured active
  semantic surfaces.
- Convert active agent/rules entrypoints and `skills/README.md` reference-style keys from `[ref-N]`
  to role-based keys.

Out of scope:

- Rewriting archived OpenSpec changes or historical docs.
- Renaming guideline files.
- Adding a second rules registry or broader docs framework.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=rules-link-semantics; reuse=extend; change=active agent/rules
  entrypoint Markdown reference keys are governed by the existing native Markdown policy and must
  use semantic labels instead of generic `[ref-N]` placeholders.

---

## Impact

- Affected policy/code/tests:

  - `.config/tooling/repo/doc_native_markdown.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/markdown/reference_labels.py`
  - shared docs reference-label validation runtime
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/native_markdown.py`
  - focused unit tests for Markdown reference-label policy and guide checks

- Affected docs:

  - `AGENTS.md`
  - `rules/**/*.md` active entrypoint and guideline documents with mechanical reference keys
  - `skills/README.md`

- Risks:

  - The scoped policy must not fail historical docs with existing `[ref-N]` keys until those
    documents are intentionally migrated.
