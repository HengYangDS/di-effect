## ADDED Requirements

### Requirement: CDC Micro-Batch Advances Its Checkpoint And Watermark

A CDC micro-batch MUST run over the events of one batch with the previous checkpoint and watermark: the late policy MUST route events before the previous watermark, the watermark MUST advance to the batch's latest source time and MUST NOT move backwards, and the checkpoint MUST advance only to a later `(source_ts, source_seq)` position and MUST NOT move backwards. An empty batch MUST leave the checkpoint and the watermark unchanged, and an unknown late policy MUST be refused.

#### Scenario: the late policy routes a late event against the previous watermark

- GIVEN a previous watermark at 10:00 and a batch holding an event at 09:59 and one at 10:01
- WHEN the micro-batch runs under `drop`, `reprocess` or `quarantine`
- THEN the 09:59 event MUST be dropped, accepted or quarantined as the policy names, and the 10:01 event MUST be accepted under every policy
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_late_events_are_routed_against_the_previous_watermark

#### Scenario: an unknown late policy is refused

- GIVEN a policy outside `drop`, `reprocess` and `quarantine`
- WHEN the micro-batch runs, with or without events
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_an_unknown_policy_is_refused

#### Scenario: the watermark advances and never moves backwards

- GIVEN a previous watermark at 10:00
- WHEN a batch's latest source time is 10:05, or every event is before 10:00
- THEN the next watermark MUST be 10:05, or remain 10:00
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_the_watermark_advances_and_never_moves_backwards

#### Scenario: the checkpoint advances and never moves backwards

- GIVEN a checkpoint at `(10:00, 5)`
- WHEN a batch's last event is later than `(10:00, 5)`, or every event is at or before it
- THEN the next checkpoint MUST be the batch's last event, or remain the previous checkpoint
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_the_checkpoint_advances_and_never_moves_backwards

#### Scenario: an empty batch keeps the checkpoint and the watermark

- GIVEN a previous checkpoint and watermark
- WHEN the micro-batch runs with no events
- THEN the accepted, dropped and quarantined lists MUST be empty and the checkpoint and watermark MUST be the previous ones
- Acceptance:
  tests/unit/di_effect_data/cdc/test_micro_batch.py::test_an_empty_batch_keeps_the_checkpoint_and_watermark
