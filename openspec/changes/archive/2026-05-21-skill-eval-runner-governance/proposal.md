# Proposal: Add Skill Eval Runner

---

## Why

The portfolio now has `skills/<skill>/eval.yaml` contracts, but without a first-class report command
the proof remains scattered across static scanning and manual review. Skill evolution needs one
repeatable artifact that says which eval contracts exist, which cases pass, and which referenced
skills, pre-reads, or validation commands are invalid.

---

## What Changes

In scope:

- Add `di-effect repo opportunity skill-eval`.
- Emit JSON and Markdown eval reports under `var/artifacts/skills/`.
- Reuse the eval parsing and validation rules from skill opportunity scanning.
- Resolve declared validation commands against the public command plane without executing them.
- Add a closeout gate mode that exits non-zero when failing eval findings remain.
- Update skill-evolution guidance to run the eval report before closeout.

Out of scope:

- Running LLM prompts automatically.
- Executing arbitrary `validation_commands`.
- Replacing `skill-scan` opportunity rows or activation contracts.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-eval-harness; reuse=extend; change=skill eval contracts
  MUST have a deterministic static report command that summarizes contract and case status while
  resolving referenced skills, pre-read paths, and validation commands without executing prompt
  text; facet:lifecycle=runtime,validation; facet:surface=skills,cli,docs

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_contract.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_report.py`][ref-2]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`][ref-3]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-4]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/artifacts/skill_opportunities.py`][ref-5]
  - [`packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`][ref-6]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-7]
  - [`tests/unit/di_effect_tooling/test_opportunity_defaults.py`][ref-8]
  - [`skills/di-effect-skill-evolution-ops/eval.yaml`][ref-9]

- Interfaces, migrations, or operational risks:

  - The runner is additive and local-artifact-only.
  - Prompt text is reported but not executed.
  - Declared validation commands are resolved against registered `di-effect` command-plane surfaces.
  - `--fail-on-findings` makes failing eval findings suitable for closeout gates.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_contract.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_eval_report.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/artifacts/skill_opportunities.py
[ref-6]: ../../../../packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json
[ref-7]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-8]: ../../../../tests/unit/di_effect_tooling/test_opportunity_defaults.py
[ref-9]: ../../../../skills/di-effect-skill-evolution-ops/eval.yaml
