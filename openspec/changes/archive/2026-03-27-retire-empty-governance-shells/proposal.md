# Proposal: Retire empty governance shells

______________________________________________________________________

## Intent

Remove tracked empty baseline artifacts and their surrounding governance scaffolding once the
repository no longer carries real baseline debt.

______________________________________________________________________

## Scope

In scope:

- retire the tracked empty `ty`, `vale`, and `pydoclint` baseline artifacts under
  `rules/lint/baselines/`;
- remove `ty`-specific baseline governance surfaces that only exist to manage a zero-entry
  baseline; and
- refresh runners, policy docs, and generated inventories so missing tracked baselines mean zero
  debt rather than a request to regenerate an empty file.

Out of scope:

- changing `ty`, `vale`, or `pydoclint` lint semantics;
- introducing replacement waivers or new tracked baselines; and
- retiring the empty doc-size exemption shell under `docs/.size_exemptions.txt` in this change.

______________________________________________________________________

## Approach

Convert the repository from "tracked empty baseline" mode to baseline-free strict mode. Delete the
empty artifacts, remove `ty` baseline governance and reporting hooks, and make the remaining
runtime surfaces interpret a missing tracked baseline as an empty comparator set.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=retire tracked empty proof baselines and require policy/runtime
  surfaces to treat missing tracked baselines as zero debt instead of requiring empty placeholder
  files

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `rules/lint/baselines/pydoclint-baseline.json`
  - `rules/lint/baselines/ty-baseline.json`
  - `rules/lint/baselines/vale-baseline.json`
  - [.config/tooling/repo/format_selection.toml](../../../../.config/tooling/repo/format_selection.toml)
  - [.config/tooling/repo/config_layout.toml](../../../../.config/tooling/repo/config_layout.toml)
  - `.config/tooling/repo/ty_baseline.toml`
  - [.config/lint/python/README.md](../../../../.config/lint/python/README.md)
  - [.config/lint/prose/README.md](../../../../.config/lint/prose/README.md)
  - [scripts/run/run_ty.py](../../../../scripts/run/run_ty.py)
  - [scripts/run/run_vale.py](../../../../scripts/run/run_vale.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/run/policy/change_flags.py](../../../../scripts/run/policy/change_flags.py)
  - `scripts/checks/check_ty_baseline.py`
  - `scripts/maintenance/generate_ty_baseline_report.py`
  - `scripts/maintenance/plan_ty_debt_waves.py`
  - [scripts/README.md](../../../../scripts/README.md)
  - [justfile](../../../../justfile)
  - [docs/guides/reference/runbook-registry.md](../../../../docs/guides/reference/runbook-registry.md)
  - [docs/guides/reference/format-selection-guide.md](../../../../docs/guides/reference/format-selection-guide.md)
  - [docs/guides/reference/repo-governance-operating-model-appendices-assurance-and-rules.md](../../../../docs/guides/reference/repo-governance-operating-model-appendices-assurance-and-rules.md)

- Interfaces, migrations, or operational risks:

  - Developers will no longer refresh or govern empty tracked lint baselines.
  - `run_ty` and `run_vale` remain usable, but a missing tracked baseline now means strict
    zero-debt behavior.

______________________________________________________________________

## Affected Specs

- [openspec/specs/proof-baseline/spec.md](../../../specs/proof-baseline/spec.md)
