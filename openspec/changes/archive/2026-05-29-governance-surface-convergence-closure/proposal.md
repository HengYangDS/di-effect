# Proposal: Governance Surface Convergence Closure

---

## Why

The current governance surfaces already cover many of the requested phases, but several critical
facts still lived as scattered tests, prose, or operator memory: `.config/ci` role layout, Pydantic
optionality, the Typer-to-Cyclopts decision boundary, semantic reference-key scope for active
reference docs, and evidence storage format rules.

This change closes those residuals by moving them into existing policy owners and proof gates. It
does not create new capability owners or new skill families.

---

## What Changes

In scope:

- Promote `.config/ci` role directories into config-layout policy and gate them directly.
- Bind non-portability hosted CI jobs to the root default Python while leaving portability matrices
  on the declared supported range.
- Record Pydantic optionality and Typer/Cyclopts migration gates as loaded policy.
- Extend semantic reference-key validation to active `.config` and `docs/guides/reference` Markdown,
  and migrate current `[ref-N]` definitions to semantic keys.
- Bind guideline route steps back to the declared guideline taxonomy.
- Move evidence JSONL threshold, parser, projection, and `orjson` gate decisions into format
  selection policy.
- Add skill-proof closeout coverage for dev/master hosted GitLab CI publication evidence.

Out of scope:

- No full CLI framework migration from Typer to Cyclopts without benchmark and parity evidence.
- No conversion of append-only JSONL streams to SQLite, Parquet, or another projection format in
  this batch.
- No rewrite of archived historical OpenSpec or docs evidence.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=governance-runtime-surfaces; reuse=extend; change=make CI Python
  defaults, dependency optionality, CLI framework replacement gates, and `.config/ci` layout role
  ownership machine-checkable; facet:surface=schema
- `agent-surface-contracts`: subject=agent-rules-and-doc-link-semantics; reuse=extend; change=extend
  semantic Markdown reference-key validation to active reference/config docs and bind guideline
  routes to their taxonomy owner; facet:surface=docs
- `proof-lane-execution`: subject=evidence-format-selection; reuse=extend; change=derive evidence
  storage thresholds and parser/projection decisions from format-selection policy;
  facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/config_layout.toml`
  - `.config/tooling/repo/doc_native_markdown.toml`
  - `.config/tooling/repo/format_selection.toml`
  - `.config/tooling/repo/optional_dependencies.toml`
  - `.config/tooling/repo/cli_framework.toml`
  - `.config/tooling/repo/skill_proofs.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/config/layout_policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/layout/config.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/format/policy/state.py`

- Interfaces, migrations, or operational risks:

  - Active docs now reject generic reference keys in more surfaces.
  - `.config/ci` flat-file regressions fail through config-layout policy.
  - `orjson` remains gated on measured evidence rather than preference.
