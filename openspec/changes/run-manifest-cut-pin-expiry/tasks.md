# Tasks

## 1. Cut vector and run manifest

- [x] 1.1 Model the cut vector and run manifest. Done when
      `io/storage/lakehouse/run_manifest.py` holds `CutEntry`, `Cut`, `TableDigest`, `RunManifest`,
      `table_digest` and `require_recorded_cut`, an invalid cut or a missing field is refused, a
      digest is independent of file order and sensitive to every field, and a recorded cut that
      differs in any entry is refused.

## 2. Pin registry and fail-closed pinned read

- [x] 2.1 Declare the pin registry, its shared lock and register and release. Done when
      `io/storage/lakehouse/pins.py` holds `REGISTRY_DDL`, `PIN_CLASSES`, `REGISTRY_LOCK_KEY`,
      `acquire_lock`, `release_lock`, `register_pins`, `release_pins` and `unreleased_pins`,
      register and release take the shared lock, and an unknown pin class is refused.
- [x] 2.2 Read a pin vector fail-closed. Done when `pins.py` holds `PinnedRead`, `require_pins`,
      `require_horizon` and `read_pinned`, a missing cross-catalog pin, an absent or expired
      snapshot and a read past the reproducibility horizon fail closed, and a pinned read inside
      the horizon reads each catalog at its pinned snapshot.

## 3. Keep-set job

- [x] 3.1 Run the keep-set job. Done when `io/storage/lakehouse/keep_set.py` holds `KeepSetResult`
      and `run_keep_set`, it takes the shared lock, expires explicit unpinned snapshot versions
      only, keeps pinned snapshots and pins registered before the recheck, never passes
      `older_than`, and exports `(snapshot_id, snapshot_time, changes)` to the audit table.

## 4. Row-level as_of precondition

- [x] 4.1 Refuse a physical UPDATE or DELETE contract with a row-level `as_of` read. Done when
      `validate_dataset_contract` reports such a contract unless it declares a derived table with
      no row-level `as_of` read and a reproducibility horizon, and accepts an append-only closing
      version zipper.

## 5. Guide and T3 baseline

- [x] 5.1 Write the guide and record the T3 baseline. Done when
      `docs/guides/data-platform/lake-pins-and-expiry.md` describes the manifest, registry,
      keep-set, pinned read, contract check and T3 snapshot-scale baseline, and the guide index
      lists it.

## 6. Tests and specification

- [x] 6.1 Cover the manifest, registry, keep-set, pinned read and contract check. Done when the
      tests falsify each clause of the five requirements.
- [x] 6.2 Add the `research-lake` delta. Done when its scenarios name the tests that falsify them
      and `openspec validate --all --strict --json` passes.
