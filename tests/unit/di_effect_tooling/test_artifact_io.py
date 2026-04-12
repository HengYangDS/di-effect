"""Tests for ``di_effect_tooling.repo.artifact_io``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.repo.artifact_io import load_artifact_rows
from di_effect_tooling.repo.artifact_io import write_history_snapshot
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file


def test_load_artifact_mapping_returns_empty_dict_for_missing_path(tmp_path):
    payload = load_artifact_mapping(tmp_path / 'missing.json')

    assert payload == {}


def test_load_artifact_mapping_returns_empty_dict_for_utf8_bom_json(tmp_path):
    report_path = tmp_path / 'report.json'
    report_path.write_text('\ufeff{"ok": true}', encoding='utf-8')

    assert load_artifact_mapping(report_path) == {}


def test_load_artifact_rows_filters_non_mapping_rows(tmp_path):
    report_path = tmp_path / 'opportunities.json'
    write_json_document_file(
        report_path,
        {'opportunities': [{'id': 'one'}, 'bad-row', 1, {'id': 'two'}]},
        indent=None,
        ensure_ascii=True,
    )

    rows = load_artifact_rows(report_path)

    assert rows == [{'id': 'one'}, {'id': 'two'}]


def test_write_history_snapshot_writes_timestamped_json(tmp_path):
    report_path = tmp_path / 'opportunities.json'
    payload = {'ok': True}

    history_path = write_history_snapshot(report_path, payload, stem='opportunities')

    assert history_path.parent == report_path.parent / 'history'
    assert history_path.name.startswith('opportunities_')
    assert load_json_mapping_file(history_path) == payload
