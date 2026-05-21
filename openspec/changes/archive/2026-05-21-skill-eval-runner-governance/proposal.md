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

  - skill eval contract, report, scan, and command modules
  - skill opportunity artifact registration
  - command-plane catalog entries
  - opportunity defaults and command tests
  - skill-evolution eval contract

- Interfaces, migrations, or operational risks:

  - The runner is additive and local-artifact-only.
  - Prompt text is reported but not executed.
  - Declared validation commands are resolved against registered `di-effect` command-plane surfaces.
  - `--fail-on-findings` makes failing eval findings suitable for closeout gates.
