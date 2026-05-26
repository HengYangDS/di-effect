"""Tests for chronicle row loading helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.chronicle.loading as module
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_chronicle_row_loaders_filter_kernel_and_transition_rows(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'recorded_at_utc': '2099-01-02T00:00:00Z',
                'task_id': 'task-1',
            },
            {
                'type': 'task.update',
                'ts': '2099-01-03T00:00:00Z',
                'task_id': 'task-1',
            },
        ],
    )

    assert len(module.load_chronicle_rows(chronicle_path)) == 3
    assert len(module.load_kernel_chronicle_rows(chronicle_path)) == 2
    assert module.load_transition_chronicle_rows(chronicle_path) == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'event_type': 'task.add',
            'recorded_at_utc': '2099-01-02T00:00:00Z',
            'task_id': 'task-1',
        }
    ]


def test_load_chronicle_rows_compacts_legacy_large_ref_fields(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    refs = [
        f'packages/demo/{index}.py' for index in range(module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 5)
    ]
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'inscription_refs': refs,
                'paths': refs,
            },
        ],
    )

    row = module.load_chronicle_rows(chronicle_path)[0]

    assert row['inscription_refs'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert row['paths'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert row['inscription_ref_count'] == len(refs)
    assert row['path_ref_count'] == len(refs)
    assert row['inscription_refs_truncated'] is True
    assert row['paths_truncated'] is True


def test_load_chronicle_rows_compacts_legacy_large_payload_ref_fields(
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    refs = [
        f'packages/demo/{index}.py' for index in range(module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 5)
    ]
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
                    'paths': refs,
                    'inscription_refs': refs,
                },
            },
        ],
    )

    row = module.load_chronicle_rows(chronicle_path)[0]
    payload = row['payload']

    assert isinstance(payload, dict)
    assert payload['files'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert payload['paths'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert payload['inscription_refs'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert payload['file_ref_count'] == len(refs)
    assert payload['path_ref_count'] == len(refs)
    assert payload['inscription_ref_count'] == len(refs)
    assert payload['files_truncated'] is True
    assert payload['paths_truncated'] is True
    assert payload['inscription_refs_truncated'] is True


def test_iter_chronicle_rows_yields_compacted_rows(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    refs = [
        f'packages/demo/{index}.py' for index in range(module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT + 1)
    ]
    write_jsonl_documents_file(
        chronicle_path,
        [{'type': 'kernel.chronicle', 'entry_kind': 'transition', 'paths': refs}],
    )

    row = next(module.iter_chronicle_rows(chronicle_path))

    assert row['paths'] == refs[: module.CHRONICLE_LOAD_REF_PREVIEW_LIMIT]
    assert row['path_ref_count'] == len(refs)


def test_load_runtime_chronicle_rows_filters_temporal_runtime_rows(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'workflow_id': 'wf-1',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'autonomy',
                'workflow_id': 'wf-2',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'payload': {'runtime': 'temporal'},
                'workflow_id': 'wf-3',
            },
        ],
    )

    assert module.load_runtime_chronicle_rows(
        chronicle_path,
        runtime='temporal',
        max_rows=1,
    ) == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'payload': {'runtime': 'temporal'},
            'workflow_id': 'wf-3',
        }
    ]
