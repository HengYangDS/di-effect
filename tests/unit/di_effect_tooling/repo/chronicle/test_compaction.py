"""Tests for physical Chronicle compaction."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.chronicle.compaction as module
from di_effect_tooling.repo.chronicle.loading import CHRONICLE_LOAD_REF_PREVIEW_LIMIT
from tests._json import load_jsonl_documents
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_compact_chronicle_file_archives_original_and_rewrites_bounded_rows(
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    archive_dir = tmp_path / 'var' / 'tools' / 'control_plane' / 'archive'
    refs = [f'packages/demo/{index}.py' for index in range(CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 5)]
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'inscription_refs': refs,
                'paths': refs,
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
            },
        ],
    )

    result = module.compact_chronicle_file(chronicle_path, archive_dir=archive_dir)

    assert result['status'] == 'compacted'
    assert result['row_count'] == 2
    assert result['changed_row_count'] == 1
    assert result['truncated_field_count'] == 2
    archive_path = Path(str(result['archive_path']))
    assert archive_path.is_file()
    compacted = load_jsonl_documents(chronicle_path)
    archived = load_jsonl_documents(archive_path)
    assert compacted[0]['inscription_refs'] == refs[:CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert compacted[0]['paths'] == refs[:CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert compacted[0]['inscription_ref_count'] == len(refs)
    assert compacted[0]['path_ref_count'] == len(refs)
    assert archived[0]['inscription_refs'] == refs


def test_compact_chronicle_file_dry_run_does_not_rewrite(
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    archive_dir = tmp_path / 'archive'
    refs = [f'packages/demo/{index}.py' for index in range(CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 1)]
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [{'type': 'kernel.chronicle', 'entry_kind': 'transition', 'inscription_refs': refs}],
    )

    result = module.compact_chronicle_file(
        chronicle_path,
        archive_dir=archive_dir,
        dry_run=True,
    )

    assert result['status'] == 'dry-run'
    assert result['changed_row_count'] == 1
    assert not archive_dir.exists()
    assert load_jsonl_documents(chronicle_path)[0]['inscription_refs'] == refs


def test_compact_chronicle_file_rewrites_nested_payload_reference_fields(
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    archive_dir = tmp_path / 'archive'
    refs = [f'packages/demo/{index}.py' for index in range(CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 1)]
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'payload': {
                    'type': 'task.update',
                    'task_id': 'task-1',
                    'files': refs,
                },
            },
        ],
    )

    result = module.compact_chronicle_file(chronicle_path, archive_dir=archive_dir)

    assert result['status'] == 'compacted'
    assert result['changed_row_count'] == 1
    assert result['truncated_field_count'] == 1
    compacted = load_jsonl_documents(chronicle_path)
    archived = load_jsonl_documents(Path(str(result['archive_path'])))
    assert compacted[0]['payload']['files'] == refs[:CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert compacted[0]['payload']['file_ref_count'] == len(refs)
    assert compacted[0]['payload']['files_truncated'] is True
    assert archived[0]['payload']['files'] == refs
