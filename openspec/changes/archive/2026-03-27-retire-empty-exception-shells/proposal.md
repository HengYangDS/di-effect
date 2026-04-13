# Proposal: Retire empty exception shells

______________________________________________________________________

## Intent

Remove tracked empty exception registries and exemption placeholder files once the repository no
longer carries live waivers behind them.

______________________________________________________________________

## Scope

In scope:

- retire the tracked empty `format_exceptions.toml` and
  `section_governance_exceptions.toml` registries plus their sidecar metadata;
- retire the empty `docs/.size_exemptions.txt` shell file; and
- refresh policy loaders, docs, and generated governance surfaces so missing default exception
  registries mean zero active waivers rather than a request to keep empty placeholders.

Out of scope:

- changing the underlying format-selection, section-governance, or doc-size rule semantics beyond
  missing-registry handling;
- adding new waiver systems or replacement placeholder files; and
- widening `.txt` usage beyond the tracked requirement/snapshot/runtime surfaces already governed
  by policy.

______________________________________________________________________

## Approach

Convert the repository from "tracked empty exception shell" mode to zero-waiver strict mode.
Delete the empty registries and exemption file, keep the registry loaders optional when the default
paths are absent, and refresh generated governance docs so the official surface no longer requires
empty placeholders.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=retire tracked empty exception registries and exemption shells so
  missing default waiver files mean zero active debt instead of requiring empty placeholders

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/format_exceptions.toml`
  - `.config/tooling/repo/format_exceptions.toml.meta.toml`
  - `.config/tooling/repo/section_governance_exceptions.toml`
  - `.config/tooling/repo/section_governance_exceptions.toml.meta.toml`
  - `docs/.size_exemptions.txt`
  - [.config/tooling/repo/format_selection.toml](../../../../.config/tooling/repo/format_selection.toml)
  - [.config/tooling/repo/config_layout.toml](../../../../.config/tooling/repo/config_layout.toml)
  - [.config/tooling/repo/section_governance.toml](../../../../.config/tooling/repo/section_governance.toml)
  - [packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py)
  - [scripts/checks/check_section_governance.py](../../../../scripts/checks/check_section_governance.py)
  - [.config/lint/toml/README.md](../../../../.config/lint/toml/README.md)
  - [.config/tooling/README.md](../../../../.config/tooling/README.md)
  - [.config/tooling/automation/README.md](../../../../.config/tooling/automation/README.md)
  - [docs/guides/reference/format-selection-guide.md](../../../../docs/guides/reference/format-selection-guide.md)
  - [docs/guides/reference/repo-governance-operating-model-appendices-core-surfaces.md](../../../../docs/guides/reference/repo-governance-operating-model-appendices-core-surfaces.md)

- Interfaces, migrations, or operational risks:

  - Developers will no longer keep empty exception registries or an empty doc-size exemption file
    tracked just to satisfy policy loaders.
  - Custom exception registries remain supported, but the default absence now means strict
    zero-waiver operation.

______________________________________________________________________

## Affected Specs

- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
