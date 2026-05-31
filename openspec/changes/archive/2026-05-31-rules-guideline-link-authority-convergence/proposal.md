# Proposal: Rules Guideline Link Authority Convergence

---

## Why

Rules, guidelines, tracked skills, and host projections already reject generic visible Markdown link
labels such as `source` and `reference`. The remaining weakness is that authority links can still
use raw path labels such as `system/tao.md`, which makes the interface harder to scan and lets
projection surfaces drift away from canonical role language.

This change tightens the existing semantic Markdown policy and guide gate so link text identifies
the target role, while keeping `.aiassistant/rules` as a thin host projection and keeping
`rules/guidelines` under the existing taxonomy owner.

---

## What Changes

In scope:

- Extend the native Markdown reference-label policy with canonical labels for high-value authority
  targets.
- Reuse the existing reference-label validation runtime from `control-plane check guide` instead of
  creating a second rules parser.
- Normalize `rules/guidelines`, `AGENTS.md`, `.aiassistant/rules`, and `skills/README.md` link text
  where the new policy applies.
- Add focused tests and OpenSpec deltas proving the anti-regression behavior.

Out of scope:

- Rewriting every Markdown link in the repository.
- Creating a new rules authority layer or a second link-label policy.
- Moving Python runtime, dependency, CLI framework, CI parity, or skill storage work into this batch
  unless a hard Phase 1 gate requires it.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-markdown-authority-labels; reuse=extend; change=canonical
  authority targets declare accepted visible link labels through the native Markdown policy and the
  reference-label checker rejects raw-path labels in governed live surfaces.
- `agent-surface-contracts`: subject=agent-rule-projection-labels; reuse=extend; change=agent guide
  contract validation includes tracked skill and host projection surfaces in the shared semantic
  reference-label runtime so rule and projection regressions fail in `control-plane check guide`.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/doc_native_markdown.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/markdown/reference_labels.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`
  - `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_guide.py`
  - `AGENTS.md`, `rules/**`, `.aiassistant/rules/**`, and `skills/README.md`

- Interfaces, migrations, or operational risks:

  - Existing `di-effect docs check content reference-labels` and
    `di-effect control-plane check guide` become stricter for configured live surfaces only.
  - Archived records remain outside the default scan.
