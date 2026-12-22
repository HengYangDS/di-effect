"""Tests for the run manifest, the cut vector and the table file digest."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

import pytest
from attrs.exceptions import FrozenInstanceError

from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.run_manifest import Cut
from di_effect_data.io.storage.lakehouse.run_manifest import CutEntry
from di_effect_data.io.storage.lakehouse.run_manifest import RunManifest
from di_effect_data.io.storage.lakehouse.run_manifest import TableDigest
from di_effect_data.io.storage.lakehouse.run_manifest import require_recorded_cut
from di_effect_data.io.storage.lakehouse.run_manifest import table_digest

# ============================================================================
# Test Data
# ============================================================================

_FIRST = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
_SECOND = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
_FILES = [("part-002.parquet", 20, 3), ("part-001.parquet", 10, 2)]


def _cut() -> Cut:
    return Cut((CutEntry("facts", 7, _FIRST), CutEntry("research", 3, _SECOND)))


def _manifest() -> RunManifest:
    return RunManifest(
        run_id="run-1",
        cut=_cut(),
        knowledge_cutoff=datetime(2026, 1, 5, 9, 30, tzinfo=UTC),
        rules_as_of=datetime(2026, 1, 5, 8, 0, tzinfo=UTC),
        contract_version="1.0.0",
        read_mode="pinned",
        table_digests=(TableDigest("facts", "curated.bars", table_digest(_FILES)),),
        subject="owner",
        actor="agent",
        policy_version="policy-1",
        approval_id="approval-1",
    )


def _recorded(cut: Cut) -> list[dict[str, object]]:
    return [
        {"catalog": entry.catalog, "snapshot_id": entry.snapshot_id, "commit_ts": entry.commit_ts}
        for entry in cut.entries
    ]


# ============================================================================
# Tests
# ============================================================================


def test_a_manifest_records_the_cut_digests_and_identity() -> None:
    manifest = _manifest()

    assert manifest.run_id == "run-1"
    assert [(e.catalog, e.snapshot_id, e.commit_ts) for e in manifest.cut.entries] == [
        ("facts", 7, _FIRST),
        ("research", 3, _SECOND),
    ]
    assert manifest.knowledge_cutoff == datetime(2026, 1, 5, 9, 30, tzinfo=UTC)
    assert manifest.rules_as_of == datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    assert manifest.contract_version == "1.0.0"
    assert manifest.read_mode == "pinned"
    assert manifest.table_digests[0].catalog == "facts"
    assert manifest.table_digests[0].table == "curated.bars"
    assert manifest.subject == "owner"
    assert manifest.actor == "agent"
    assert manifest.policy_version == "policy-1"
    assert manifest.approval_id == "approval-1"
    with pytest.raises(FrozenInstanceError):
        manifest.run_id = "run-2"  # type: ignore[misc]


def test_table_digest_is_order_independent_and_changes_with_any_field() -> None:
    digest = table_digest(_FILES)

    assert digest == "faf4502d4c4b6c4d081b5e220b75f79ca7d8e3465d0986c16a9154b222b01b9b"
    assert table_digest(list(reversed(_FILES))) == digest
    assert table_digest([("part-002.parquet", 20, 3), ("part-001.parquet", 11, 2)]) != digest
    assert table_digest([("part-002.parquet", 20, 3), ("part-001.parquet", 10, 4)]) != digest
    assert table_digest([("part-002.parquet", 20, 3), ("part-003.parquet", 10, 2)]) != digest
    assert table_digest([]) == table_digest(())
    for bad in (
        [("", 1, 1)],
        [("a.parquet", -1, 1)],
        [("a.parquet", True, 1)],
        [("a.parquet", 1, 1.5)],
        [("a.parquet", 1)],
        [("a.parquet", 1, 1), ("a.parquet", 2, 2)],
    ):
        with pytest.raises(ValueError):
            table_digest(bad)  # type: ignore[arg-type]


def test_recorded_cut_must_match_the_manifest_item_by_item() -> None:
    cut = _cut()
    require_recorded_cut(cut, _recorded(cut))

    differing_snapshot = _recorded(cut)
    differing_snapshot[0]["snapshot_id"] = 8
    with pytest.raises(LakeError, match="facts"):
        require_recorded_cut(cut, differing_snapshot)

    differing_time = _recorded(cut)
    differing_time[1]["commit_ts"] = datetime(2026, 1, 5, 10, 1, tzinfo=UTC)
    with pytest.raises(LakeError, match="research"):
        require_recorded_cut(cut, differing_time)

    missing = _recorded(cut)[:1]
    with pytest.raises(LakeError, match="missing catalog 'research'"):
        require_recorded_cut(cut, missing)

    extra = [*_recorded(cut), {"catalog": "other", "snapshot_id": 1, "commit_ts": _FIRST}]
    with pytest.raises(LakeError, match="not in the manifest"):
        require_recorded_cut(cut, extra)

    twice = [*_recorded(cut), _recorded(cut)[0]]
    with pytest.raises(LakeError, match="twice"):
        require_recorded_cut(cut, twice)

    with pytest.raises(LakeError, match="no catalog"):
        require_recorded_cut(cut, [{"snapshot_id": 1, "commit_ts": _FIRST}])


def test_manifest_and_cut_refuse_invalid_input() -> None:
    with pytest.raises(ValueError, match="at least one catalog"):
        Cut(())
    with pytest.raises(ValueError, match="CutEntry"):
        Cut(("facts",))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="CutEntry"):
        Cut("ab")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="twice"):
        Cut((CutEntry("facts", 1, _FIRST), CutEntry("facts", 2, _SECOND)))
    with pytest.raises(ValueError, match="snapshot_id"):
        CutEntry("facts", -1, _FIRST)
    with pytest.raises(ValueError, match="timezone-aware"):
        CutEntry("facts", 1, datetime(2026, 1, 5, 9, 0))  # noqa: DTZ001 - naive by design
    with pytest.raises(ValueError, match="catalog"):
        CutEntry("bad-name", 1, _FIRST)

    good = _manifest()
    replacements: list[dict[str, object]] = [
        {"run_id": " "},
        {"contract_version": ""},
        {"subject": ""},
        {"actor": " "},
        {"policy_version": ""},
        {"approval_id": ""},
        {"read_mode": "latest"},
        {"table_digests": ()},
        {"knowledge_cutoff": datetime(2026, 1, 5, 9, 30)},  # noqa: DTZ001 - naive by design
    ]
    for change in replacements:
        with pytest.raises(ValueError):
            RunManifest(**{**_fields(good), **change})  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="twice"):
        RunManifest(
            **{
                **_fields(good),
                "table_digests": (good.table_digests[0], good.table_digests[0]),
            }
        )
    with pytest.raises(ValueError, match="TableDigest"):
        RunManifest(**{**_fields(good), "table_digests": ("x",)})  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="not in the cut"):
        RunManifest(
            **{
                **_fields(good),
                "table_digests": (TableDigest("other", "curated.bars", table_digest(_FILES)),),
            }
        )
    with pytest.raises(ValueError, match="digest"):
        TableDigest("facts", "curated.bars", "not-a-digest")
    with pytest.raises(ValueError, match="table"):
        TableDigest("facts", "curated.bars.extra", table_digest(_FILES))


def _fields(manifest: RunManifest) -> dict[str, object]:
    return {
        "run_id": manifest.run_id,
        "cut": manifest.cut,
        "knowledge_cutoff": manifest.knowledge_cutoff,
        "rules_as_of": manifest.rules_as_of,
        "contract_version": manifest.contract_version,
        "read_mode": manifest.read_mode,
        "table_digests": manifest.table_digests,
        "subject": manifest.subject,
        "actor": manifest.actor,
        "policy_version": manifest.policy_version,
        "approval_id": manifest.approval_id,
    }
