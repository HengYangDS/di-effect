# Proposal: Publish Compare Verdicts to an Append-Only Log in the Lake

## Why

A passing compare returns verdict rows and nothing stores them. The flip guard compares with "the
last published verdict", the rule replay reads old verdicts at old cutoffs, and the checked write
exists to publish a decision; none of them has a caller. DR-0060 puts the verdicts of data whose
authority is the lake into the lake, append-only.

Storing them shows two faults in the compare. An evidence reference names the dataset, the two
sources and the cutoff, so two days compared at one cutoff share one reference. And a compare rerun
at the cutoff it was published at says that its verdict supersedes itself, so it cannot be told
from a different verdict.

## What Changes

- **Verdict log.** `io/storage/lakehouse/verdicts.py` adds `ensure_verdict_log`,
  `publish_verdicts` and `last_verdicts` over two tables, `lake_verdicts` and
  `lake_compare_evidence`.
- **Publication.** The verdicts and the evidence row they name commit together, through
  `run_checked_write` on the tables the compare read. Each key's new verdict must be later than its
  last published one and supersede exactly that one. The same verdicts published again write
  nothing.
- **Reading.** `last_verdicts` returns each key's last verdict at a knowledge cutoff, in the form
  `compare_sources` takes as `previous_verdicts`.
- **Compare.** An evidence reference ends with the input digest. A rerun at a published cutoff
  gives the published verdict, with what that verdict supersedes.
- **Documentation.** The two data-platform guides show the check, the publication and the replay.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: adds the requirement `Published Verdicts Form One Append-Only Log`.
- `data-platform`: `Verdicts And Evidence` states what an evidence reference identifies and what a
  rerun gives.

## Impact

- New `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/verdicts.py`; `contract/compare.py`.
- New `tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py` and
  `tests/integration/di_effect_data/test_ducklake_verdicts.py`; compare tests; `noxfile.py`.
- `docs/guides/data-platform/domain-and-contract.md` and `ducklake-research-zone.md`.

The text of an evidence reference changes. Nothing stores one yet.

Out of scope: storing claims, differences, corrections, release approvals or blocked compares;
writing the published values themselves; verdicts for data that DolphinDB serves.
