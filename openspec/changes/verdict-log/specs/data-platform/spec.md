## MODIFIED Requirements

### Requirement: Verdicts And Evidence

The platform MUST record a verdict row for every published value, naming the winning source, rule
version, input digest, evidence reference, knowledge time and the verdict it supersedes. A
correction MUST keep the source identity as provenance, and an earlier knowledge cutoff MUST read
the earlier value and the earlier verdict. An evidence reference MUST identify the compared inputs,
and a compare run again at the cutoff it was published at MUST give the published verdict.

#### Scenario: an earlier cutoff reads the old value and the old verdict

- GIVEN a correction published at a later knowledge time and a verdict that supersedes an earlier
  verdict
- WHEN the corrected view and the verdicts are read at the earlier cutoff
- THEN the old value MUST be returned without the later correction
- AND the earlier verdict MUST be returned and MUST name the verdict it supersedes
- AND a revocation MUST cancel its correction only from the revocation's knowledge time
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_an_earlier_cutoff_reads_the_old_value,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_verdict_supersedes_the_earlier_verdict_and_old_k_still_reads_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_revocation_cancels_a_correction_from_its_knowledge_time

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
- THEN its verdict MUST equal the published one, and MUST NOT supersede itself
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rerun_gives_the_published_verdict
