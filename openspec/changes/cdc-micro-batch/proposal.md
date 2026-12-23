# Proposal: CDC Micro-Batch Checkpoint and Watermark

## Why

DR-0059 (kept by DR-0060) makes CDC a micro-batch until P2: each batch resumes from a checkpoint
and routes late events against a watermark. The kit has the pieces, `build_checkpoint`,
`build_watermark` and `apply_late_policy`, but no step that runs one batch with them: nothing
keeps the watermark from falling back, keeps the checkpoint from regressing, or turns the routed
events into the accepted claims of the batch.

## What Changes

- **One micro-batch step.** `run_micro_batch` in `di_effect_data.cdc.micro_batch` takes the
  events of one batch with the previous checkpoint and watermark and returns the accepted,
  dropped and quarantined events of the batch and the next checkpoint and watermark.
- **Forward-only progress.** The watermark advances to the batch's latest source time and the
  checkpoint to the batch's latest position; neither moves backwards, and an empty batch leaves
  both unchanged.
- **Late policy against the previous watermark.** Events before the previous watermark are
  routed by `drop`, `reprocess` or `quarantine`; an unknown policy is refused.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the CDC micro-batch requirement with its scenarios.

## Impact

- `packages/di-effect-data/src/di_effect_data/cdc/micro_batch.py`
- `tests/unit/di_effect_data/cdc/test_micro_batch.py`
- `docs/guides/data-platform/pit-cdc/foundations.md`

Out of scope: the stream runtime, storage of claims, checkpoints or raw landing, and the
DolphinDB projection.
