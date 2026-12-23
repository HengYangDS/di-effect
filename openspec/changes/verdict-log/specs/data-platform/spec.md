## ADDED Requirements

### Requirement: A Compare Is Identified By What It Judged

An evidence reference MUST identify the dataset, both sources, the cutoffs and the compared inputs
of its compare. A compare run again at a published cutoff, on the same inputs, rules and contract,
MUST give the published verdict.

#### Scenario: an evidence reference identifies the compared inputs

- GIVEN two partitions of one dataset compared at one cutoff
- WHEN their evidence rows are built
- THEN their references MUST differ, and a compare of the same inputs run again MUST have the same
  reference
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_an_evidence_reference_identifies_its_inputs

#### Scenario: a rerun gives the published verdict

- GIVEN a verdict that supersedes an earlier one, and a rerun at its cutoff that has it as the
  previous verdict
- WHEN the compare runs
- THEN its verdict MUST equal the published one and MUST NOT supersede itself
- AND a compare under another rule version MUST supersede it
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rerun_gives_the_published_verdict,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_another_rules_verdict_at_the_same_cutoff_is_superseded
