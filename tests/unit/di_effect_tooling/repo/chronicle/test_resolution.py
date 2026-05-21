"""Tests for chronicle path and input resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.chronicle.loading as chronicle_loading
import di_effect_tooling.repo.chronicle.resolution as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._json import write_jsonl_documents_file
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'control_plane').mkdir(parents=True, exist_ok=True)
    return root


def _make_linked_repo_checkout(root: Path, *, primary_root: Path, worktree_name: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    gitdir = primary_root / '.git' / 'worktrees' / worktree_name
    gitdir.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text(f'gitdir: {gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'control_plane').mkdir(parents=True, exist_ok=True)
    return root


# ============================================================================
# Tests
# ============================================================================


def test_resolve_chronicle_input_prefers_chronicle_fallback_when_config_missing(
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'paths': ['packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py'],
            }
        ],
    )

    resolution = module.resolve_chronicle_input(
        root=tmp_path,
        configured_path=tmp_path / 'var' / 'custom' / 'chronicle_input.jsonl',
    )

    assert resolution['source'] == 'chronicle'
    assert resolution['fallback_used'] is True
    assert resolution['signal_status'] == 'not_requested'
    assert resolution['signal_match_count'] == 0
    assert resolution['path'] == chronicle_path


def test_resolve_chronicle_rows_reads_task_signal_from_chronicle(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'paths': ['packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py'],
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'recorded_at_utc': '2099-01-02T00:00:00Z',
                'task_id': 'skill-opp-docs-1',
                'status': 'next',
            },
        ],
    )

    rows, resolution = module.resolve_chronicle_rows(
        root=tmp_path,
        configured_path=chronicle_path,
        task_prefix='skill-opp-',
    )

    assert resolution['source'] == 'configured'
    assert resolution['fallback_used'] is False
    assert resolution['signal_status'] == 'matched'
    assert resolution['signal_match_count'] == 1
    assert resolution['path'] == chronicle_path
    assert len(rows) == 2
    assert rows[1] == {
        'type': 'kernel.chronicle',
        'entry_kind': 'transition',
        'event_type': 'task.add',
        'recorded_at_utc': '2099-01-02T00:00:00Z',
        'task_id': 'skill-opp-docs-1',
        'status': 'next',
    }


def test_resolve_runtime_fact_rows_prefers_chronicle_over_fallback(tmp_path: Path) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    fallback_path = tmp_path / 'runtime_facts.jsonl'
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'workflow_id': 'wf-1',
            }
        ],
        ensure_parent=True,
    )
    write_jsonl_documents_file(
        fallback_path,
        [{'runtime_fact_submitted': True, 'workflow_id': 'wf-retired'}],
        ensure_parent=True,
    )

    rows, resolution = module.resolve_runtime_fact_rows(
        root=tmp_path,
        runtime='temporal',
        fallback_path=fallback_path,
        max_rows=20,
        fallback_loader=lambda path, _max_rows: chronicle_loading.load_chronicle_rows(path),
        fallback_source='runtime_fact',
    )

    assert rows == [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'runtime': 'temporal',
            'workflow_id': 'wf-1',
        }
    ]
    assert resolution['source'] == 'chronicle'
    assert resolution['path'] == chronicle_path
    assert resolution['available'] is True
    assert resolution['fallback_used'] is False


def test_resolve_shared_chronicle_file_prefers_primary_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_IN_DOCKER_GATE', raising=False)
    root = tmp_path / 'task-checkout'
    primary = tmp_path / 'primary-checkout'
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: .git/worktrees/task-checkout\n', encoding='utf-8')

    shared = module.resolve_shared_chronicle_file(
        root,
        primary_worktree_resolver=lambda *args, **kwargs: TestNamespace(
            primary_worktree=TestNamespace(path=primary),
        ),
    )

    assert shared == primary / module.CHRONICLE_JSONL_REL


def test_resolve_primary_worktree_root_ignores_resolver_outside_worktree_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'scratch'
    primary = tmp_path / 'primary-checkout'
    root.mkdir(parents=True, exist_ok=True)

    resolved = module.resolve_primary_worktree_root(
        root,
        primary_worktree_resolver=lambda *args, **kwargs: TestNamespace(
            primary_worktree=TestNamespace(path=primary),
        ),
    )

    assert resolved is None


def test_resolve_primary_worktree_root_uses_control_plane_state_kernel(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_IN_DOCKER_GATE', raising=False)
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = module.resolve_primary_worktree_root(linked_root)

    assert resolved == primary_root.resolve()


def test_resolve_primary_worktree_root_stays_local_in_docker_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )
    monkeypatch.setenv('DI_EFFECT_IN_DOCKER_GATE', '1')

    resolved = module.resolve_primary_worktree_root(linked_root)

    assert resolved is None
