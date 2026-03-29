# Proposal: Optimize hook batching and artifact path defaults

---

## Why

Reduce local hook latency without weakening coverage, and replace hard-coded artifact paths in
autonomy/opportunity workflows with shared defaults plus an explicit policy gate.

---

## What Changes

In scope:

- [scripts/run/run_mypy.py](../../../../scripts/run/run_mypy.py)
- [scripts/run/run_pydoclint.py](../../../../scripts/run/run_pydoclint.py)
- [scripts/run/run_ty.py](../../../../scripts/run/run_ty.py)
- `scripts/run/target_batches.py`

  - Batch changed Python targets by `packages/<name>` so file-scoped pre-commit runs stay stable
    and avoid oversized single-process analysis graphs.

- [scripts/checks/check_package_data_layout.py](../../../../scripts/checks/check_package_data_layout.py)
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)

  - Honor manifest-scoped changed-file sets for changed-only hook execution.

- [scripts/checks/check_artifact_path_defaults.py](../../../../scripts/checks/check_artifact_path_defaults.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)

  - Enforce migrated autonomy/opportunity scripts to use shared artifact-path defaults instead of
    ad hoc `var/artifacts/...` literals.

- Temporal/autonomy maintenance scripts and related tests/docs

  - Replace hard-coded artifact-path literals with canonical defaults.

Out of scope:

- CI scheduler redesign.
- Relaxing policy gates or skipping required spec deltas.
- Reworking the Docker gate architecture itself.

---

## Impact

- Affected specs:

  - [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)

- Affected code/tests:

  - [scripts/run/run_mypy.py](../../../../scripts/run/run_mypy.py)
  - [scripts/run/run_pydoclint.py](../../../../scripts/run/run_pydoclint.py)
  - [scripts/run/run_ty.py](../../../../scripts/run/run_ty.py)
  - `scripts/run/target_batches.py`
  - [scripts/checks/check_package_data_layout.py](../../../../scripts/checks/check_package_data_layout.py)
  - [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)
  - [scripts/checks/check_artifact_path_defaults.py](../../../../scripts/checks/check_artifact_path_defaults.py)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [var/artifacts/...](../../../../var/artifacts)

- Validation:

  - Keep the targeted checks for this change green before archive.

---

## Design Notes

Introduce stable package-batch execution for type/doc hooks so pre-commit does not depend on
pre-commit’s internal file chunking heuristics. In parallel, codify artifact-path defaults behind a
dedicated policy check and migrate affected scripts onto those shared constants.
