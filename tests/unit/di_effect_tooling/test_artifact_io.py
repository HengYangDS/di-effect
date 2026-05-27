"""Tests for focused artifact IO helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.runtime.artifacts.loading import build_publication_path_fields
from di_effect_tooling.repo.runtime.artifacts.loading import load_artifact_mapping
from di_effect_tooling.repo.runtime.artifacts.loading import load_artifact_rows
from di_effect_tooling.repo.runtime.artifacts.loading import resolve_artifact_output_path
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_artifact,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_output_pair,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import write_json_document_path
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_path_pair,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import (
    write_json_mapping_artifact,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_pair
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_output
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions
from di_effect_tooling.repo.runtime.artifacts.writing.model import (
    JsonWriteOptions as JsonDocumentWriteOptions,
)
from di_effect_tooling.repo.runtime.artifacts.writing.publication import (
    write_archived_json_mapping_publication,
)
from di_effect_tooling.repo.runtime.artifacts.writing.publication import write_history_snapshot
from di_effect_tooling.repo.runtime.artifacts.writing.publication import (
    write_json_mapping_publication,
)
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_artifact
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from tests._factories import capture_write_text_path
from tests._json import load_json_mapping_file
from tests._json import load_jsonl_documents
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


def test_load_artifact_mapping_returns_empty_dict_for_missing_path(tmp_path: Path) -> None:
    payload = load_artifact_mapping(tmp_path / 'missing.json')

    assert payload == {}


def test_append_jsonl_mapping_path_appends_concrete_path(tmp_path: Path) -> None:
    output_path = append_jsonl_mapping_path(
        tmp_path / 'var' / 'artifacts' / 'events.jsonl',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/events.jsonl').resolve()
    assert load_jsonl_documents(output_path) == [{'ok': True}]


def test_append_jsonl_mapping_output_appends_repo_relative_path(tmp_path: Path) -> None:
    output_path = append_jsonl_mapping_output(
        tmp_path,
        'var/artifacts/events.jsonl',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/events.jsonl').resolve()
    assert load_jsonl_documents(output_path) == [{'ok': True}]


def test_load_artifact_mapping_returns_empty_dict_for_utf8_bom_json(tmp_path: Path) -> None:
    report_path = tmp_path / 'report.json'
    report_path.write_text('\ufeff{"ok": true}', encoding='utf-8')

    assert load_artifact_mapping(report_path) == {}


def test_load_artifact_rows_filters_non_mapping_rows(tmp_path: Path) -> None:
    report_path = tmp_path / 'opportunities.json'
    write_json_document_file(
        report_path,
        {'opportunities': [{'id': 'one'}, 'bad-row', 1, {'id': 'two'}]},
        indent=None,
        ensure_ascii=True,
    )

    rows = load_artifact_rows(report_path)

    assert rows == [{'id': 'one'}, {'id': 'two'}]


def test_write_history_snapshot_writes_timestamped_json(tmp_path: Path) -> None:
    report_path = tmp_path / 'opportunities.json'
    payload = {'ok': True}

    history_path = write_history_snapshot(report_path, payload, stem='opportunities')

    assert history_path.parent == report_path.parent / 'history'
    assert history_path.name.startswith('opportunities_')
    assert load_json_mapping_file(history_path) == payload


def test_write_history_snapshot_prunes_old_same_stem(tmp_path: Path) -> None:
    report_path = tmp_path / 'opportunities.json'
    history_root = report_path.parent / 'history'
    history_root.mkdir()
    for index in range(3):
        write_json_document_file(
            history_root / f'opportunities_20200101_00000{index}.json',
            {'index': index},
        )
    write_json_document_file(history_root / 'other_20200101_000000.json', {'keep': True})

    history_path = write_history_snapshot(
        report_path,
        {'ok': True},
        stem='opportunities',
        max_snapshots=2,
    )

    opportunity_names = sorted(path.name for path in history_root.glob('opportunities_*.json'))
    assert opportunity_names == ['opportunities_20200101_000002.json', history_path.name]
    assert (history_root / 'other_20200101_000000.json').is_file()


def test_write_json_mapping_artifact_writes_under_artifact_dir(tmp_path: Path) -> None:
    artifact_dir = tmp_path / 'var' / 'evidence' / 'wf-1'

    path = write_json_mapping_artifact(artifact_dir, 'summary.json', {'ok': True})

    assert path == artifact_dir / 'summary.json'
    assert load_json_mapping_file(path) == {'ok': True}


def test_write_json_document_artifact_returns_none_without_artifact_dir(tmp_path: Path) -> None:
    path = write_json_document_artifact(None, 'summary.json', {'ok': True})

    assert path is None
    assert not (tmp_path / 'summary.json').exists()


def test_write_json_document_artifact_creates_parent_dirs(tmp_path: Path) -> None:
    artifact_dir = tmp_path / 'var' / 'evidence' / 'wf-2'

    path = write_json_document_artifact(
        artifact_dir,
        'nested/summary.json',
        {'ok': True},
        sort_keys=True,
    )

    assert path == artifact_dir / 'nested' / 'summary.json'
    assert load_json_mapping_file(path) == {'ok': True}


def test_write_json_document_artifact_forwards_default_serializer(tmp_path: Path) -> None:
    artifact_dir = tmp_path / 'var' / 'evidence' / 'wf-3'

    path = write_json_document_artifact(
        artifact_dir,
        'summary.json',
        {'path': tmp_path / 'demo.txt'},
        default=str,
    )

    assert load_json_mapping_file(path) == {'path': str(tmp_path / 'demo.txt')}


def test_write_json_mapping_pair_writes_latest_and_archive(tmp_path: Path) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot.json'

    returned_latest, returned_archive = write_json_mapping_pair(
        latest_path,
        archive_path,
        {'ok': True},
    )

    assert returned_latest == latest_path
    assert returned_archive == archive_path
    assert load_json_mapping_file(latest_path) == {'ok': True}
    assert load_json_mapping_file(archive_path) == {'ok': True}


def test_write_json_mapping_path_accepts_canonical_options_carrier(tmp_path: Path) -> None:
    output_path = write_json_mapping_path(
        tmp_path / 'var' / 'artifacts' / 'options.json',
        {'ok': True},
        options=JsonWriteOptions(indent=None, sort_keys=False),
    )

    assert output_path == (tmp_path / 'var/artifacts/options.json').resolve()
    assert output_path.read_text(encoding='utf-8') == '{"ok":true}\n'


def test_build_publication_path_fields_returns_relative_refs(tmp_path: Path) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot.json'

    fields = build_publication_path_fields(
        tmp_path,
        latest_path=latest_path,
        archive_path=archive_path,
    )

    assert fields == {
        'latest_path': 'var/artifacts/latest.json',
        'archive_path': 'var/artifacts/archive/snapshot.json',
    }


def test_resolve_artifact_output_path_resolves_repo_relative_path(tmp_path: Path) -> None:
    resolved = resolve_artifact_output_path(tmp_path, 'var/artifacts/report.json')

    assert resolved == (tmp_path / 'var/artifacts/report.json').resolve()


def test_write_json_document_output_writes_repo_relative_path(tmp_path: Path) -> None:
    output_path = write_json_document_output(
        tmp_path,
        'var/artifacts/report.json',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert load_json_mapping_file(output_path) == {'ok': True}


def test_write_json_document_path_writes_concrete_path(tmp_path: Path) -> None:
    output_path = write_json_document_path(
        tmp_path / 'var' / 'artifacts' / 'report.json',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert load_json_mapping_file(output_path) == {'ok': True}


def test_write_json_document_path_accepts_canonical_options_carrier(tmp_path: Path) -> None:
    output_path = write_json_document_path(
        tmp_path / 'var' / 'artifacts' / 'report-options.json',
        {'ok': True},
        options=JsonDocumentWriteOptions(indent=None, sort_keys=False),
    )

    assert output_path == (tmp_path / 'var/artifacts/report-options.json').resolve()
    assert output_path.read_text(encoding='utf-8') == '{"ok":true}\n'


def test_write_json_document_path_pair_writes_json_and_text_paths(tmp_path: Path) -> None:
    json_path, text_path = write_json_document_path_pair(
        tmp_path / 'var' / 'artifacts' / 'report.json',
        {'ok': True},
        tmp_path / 'var' / 'artifacts' / 'report.md',
        '# Demo\n',
    )

    assert json_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert text_path == (tmp_path / 'var/artifacts/report.md').resolve()
    assert load_json_mapping_file(json_path) == {'ok': True}
    assert text_path.read_text(encoding='utf-8') == '# Demo\n'


def test_write_json_document_output_pair_accepts_canonical_options_carrier(tmp_path: Path) -> None:
    json_path, text_path = write_json_document_output_pair(
        tmp_path,
        'var/artifacts/report-options-pair.json',
        {'ok': True},
        'var/artifacts/report-options-pair.md',
        '# Demo\n',
        options=JsonDocumentWriteOptions(indent=None, sort_keys=False),
    )

    assert json_path == (tmp_path / 'var/artifacts/report-options-pair.json').resolve()
    assert text_path == (tmp_path / 'var/artifacts/report-options-pair.md').resolve()
    assert json_path.read_text(encoding='utf-8') == '{"ok":true}\n'
    assert text_path.read_text(encoding='utf-8') == '# Demo\n'


def test_write_json_document_output_pair_rejects_retired_json_option_aliases(
    tmp_path: Path,
) -> None:
    with pytest.raises(TypeError, match='json_encoding'):
        write_json_document_output_pair(
            tmp_path,
            'var/artifacts/report-options-pair.json',
            {'ok': True},
            'var/artifacts/report-options-pair.md',
            '# Demo\n',
            json_encoding='utf-8',
        )


def test_write_json_document_output_pair_writes_json_and_text_outputs(tmp_path: Path) -> None:
    json_path, text_path = write_json_document_output_pair(
        tmp_path,
        'var/artifacts/report.json',
        {'ok': True},
        'var/artifacts/report.md',
        '# Demo\n',
    )

    assert json_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert text_path == (tmp_path / 'var/artifacts/report.md').resolve()
    assert load_json_mapping_file(json_path) == {'ok': True}
    assert text_path.read_text(encoding='utf-8') == '# Demo\n'


def test_write_json_mapping_output_writes_repo_relative_path(tmp_path: Path) -> None:
    output_path = write_json_mapping_output(
        tmp_path,
        'var/artifacts/report.json',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert load_json_mapping_file(output_path) == {'ok': True}


def test_write_json_mapping_path_writes_concrete_path(tmp_path: Path) -> None:
    output_path = write_json_mapping_path(
        tmp_path / 'var' / 'artifacts' / 'report.json',
        {'ok': True},
    )

    assert output_path == (tmp_path / 'var/artifacts/report.json').resolve()
    assert load_json_mapping_file(output_path) == {'ok': True}


def test_write_text_path_writes_concrete_path(tmp_path: Path) -> None:
    output_path = write_text_path(
        tmp_path / 'var' / 'artifacts' / 'report.md',
        '# Demo\n',
    )

    assert output_path == (tmp_path / 'var/artifacts/report.md').resolve()
    assert output_path.read_text(encoding='utf-8') == '# Demo\n'


def test_write_text_output_writes_repo_relative_path(tmp_path: Path) -> None:
    output_path = write_text_output(
        tmp_path,
        'var/artifacts/report.md',
        '# Demo\n',
    )

    assert output_path == (tmp_path / 'var/artifacts/report.md').resolve()
    assert output_path.read_text(encoding='utf-8') == '# Demo\n'


def test_write_text_artifact_writes_under_artifact_dir(tmp_path: Path) -> None:
    artifact_dir = tmp_path / 'var' / 'evidence' / 'wf-text'

    path = write_text_artifact(artifact_dir, 'summary.md', '# Demo\n')

    assert path == artifact_dir / 'summary.md'
    assert path.read_text(encoding='utf-8') == '# Demo\n'


def test_text_artifact_projection_owns_mismatch_detection(tmp_path: Path) -> None:
    artifact_path = tmp_path / 'var' / 'artifacts' / 'report.md'
    projection = text_artifact_projection(tmp_path, artifact_path, '# Expected\n')

    assert projection.is_mismatched()

    projection.write()

    assert not projection.is_mismatched()


def test_write_json_mapping_publication_writes_indexed_artifacts(tmp_path: Path) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot.json'
    index_path = tmp_path / 'var' / 'artifacts' / 'index.jsonl'

    returned_latest, returned_archive, returned_index = write_json_mapping_publication(
        latest_path,
        archive_path,
        index_path,
        {'ok': True},
        {'status': 'pass'},
    )

    assert returned_latest == latest_path
    assert returned_archive == archive_path
    assert returned_index == index_path
    assert load_json_mapping_file(latest_path) == {'ok': True}
    assert load_json_mapping_file(archive_path) == {'ok': True}
    assert load_jsonl_documents(index_path) == [{'status': 'pass'}]


def test_write_json_mapping_publication_accepts_canonical_options_carrier(tmp_path: Path) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest-options.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot-options.json'
    index_path = tmp_path / 'var' / 'artifacts' / 'index-options.jsonl'

    write_json_mapping_publication(
        latest_path,
        archive_path,
        index_path,
        {'ok': True},
        {'status': 'pass'},
        options=JsonWriteOptions(indent=None, sort_keys=False),
    )

    assert latest_path.read_text(encoding='utf-8') == '{"ok":true}\n'
    assert archive_path.read_text(encoding='utf-8') == '{"ok":true}\n'
    assert load_jsonl_documents(index_path) == [{'status': 'pass'}]


def test_write_archived_json_mapping_publication_mirrors_and_indexes(tmp_path: Path) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot.json'
    index_path = tmp_path / 'var' / 'artifacts' / 'index.jsonl'
    write_json_document_file(
        archive_path,
        {'summary': {'status': 'ok'}},
        indent=None,
        ensure_ascii=True,
        ensure_parent=True,
    )

    payload, index_entry = write_archived_json_mapping_publication(
        latest_path,
        archive_path,
        index_path,
        index_entry_builder=lambda published: {
            'status': str(published['summary']['status']),
            **build_publication_path_fields(
                tmp_path,
                latest_path=latest_path,
                archive_path=archive_path,
            ),
        },
    )

    assert payload == {'summary': {'status': 'ok'}}
    assert index_entry == {
        'status': 'ok',
        'latest_path': 'var/artifacts/latest.json',
        'archive_path': 'var/artifacts/archive/snapshot.json',
    }
    assert load_json_mapping_file(latest_path) == {'summary': {'status': 'ok'}}
    assert load_jsonl_documents(index_path) == [index_entry]


def test_write_archived_json_mapping_publication_uses_write_text_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    latest_path = tmp_path / 'var' / 'artifacts' / 'latest.json'
    archive_path = tmp_path / 'var' / 'artifacts' / 'archive' / 'snapshot.json'
    index_path = tmp_path / 'var' / 'artifacts' / 'index.jsonl'
    write_json_document_file(
        archive_path,
        {'summary': {'status': 'ok'}},
        indent=None,
        ensure_ascii=True,
        ensure_parent=True,
    )
    captured = {}

    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.artifacts.writing.publication.write_text_path',
        capture_write_text_path(captured, content_key='payload', coerce_path=True),
    )

    payload, index_entry = write_archived_json_mapping_publication(
        latest_path,
        archive_path,
        index_path,
        index_entry_builder=lambda published: {'status': str(published['summary']['status'])},
    )

    assert payload == {'summary': {'status': 'ok'}}
    assert index_entry == {'status': 'ok'}
    assert captured == {
        'path': latest_path,
        'payload': archive_path.read_text(encoding='utf-8'),
        'kwargs': {'encoding': 'utf-8', 'newline': '\n', 'ensure_parent': True},
    }
