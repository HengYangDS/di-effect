# Proposal: Skill Relation Proof Coverage

---

## Why

The skill portfolio now has complete proof-suite coverage, but suite presence alone does not prove
the declared activation relation graph. The activation contract can declare `may_coactivate`,
`supports`, and `excludes` relations while the proof report still shows every skill as covered.

This leaves a mechanism gap: relation drift is visible only by manually comparing
`.config/tooling/repo/skill_activation_contracts.toml` with
`.config/tooling/repo/skill_proofs.yaml`. The proof system should expose that gap directly without
making a second relation registry.

---

## What Changes

In scope:

- Add `relation_coverage` to `di-effect repo opportunity skill-proof` JSON output.
- Render a `Relation Coverage` table in the proof Markdown report.
- Summarize declared, covered, uncovered, and required relation counts.
- Treat `supports` and `excludes` as required relation proof surfaces that emit warning findings
  when no composition or conflict proof case covers them.
- Project relation proof warning findings through `skill-proof-sync` into local task rows.

Out of scope:

- Replacing activation contracts as the relation authority.
- Making every `may_coactivate` pair a blocking proof requirement.
- Executing proof prompts or validation commands.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-relation-proof-coverage; reuse=extend; change=skill proof
  reports MUST project activation-contract relation coverage and task-sync actionable required
  relation gaps without duplicating the activation relation authority; facet:surface=skills,cli;
  facet:lifecycle=validation; facet:authority=repo-local

---

## Impact

- Affected code and tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/report.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/relation_coverage.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/sync.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_relation_coverage.py`

- Operational risk:

  - Proof reports gain relation coverage rows and warning findings for currently unproved `supports`
    relations.
  - `skill-proof --check --fail-on-findings` remains non-blocking for warning-only relation gaps.
