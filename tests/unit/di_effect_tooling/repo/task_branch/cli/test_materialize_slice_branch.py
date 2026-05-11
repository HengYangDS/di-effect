"""Tests for task-branch slice-materialization CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.cli.materialize_slice_branch as module
from di_effect_tooling.repo.task_branch.materialization import SliceBranchMaterializationResult
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_path(value: str) -> Path:
    return Path(value)


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_result_fields(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    pathspec = repo / 'slice_paths.txt'
    pathspec.write_text('alpha.txt\n', encoding='utf-8')
    emitted = []

    monkeypatch.setattr(module, 'repo_root', lambda: repo)
    monkeypatch.setattr(module, 'resolve_cli_path', _resolve_path)
    monkeypatch.setattr(module, 'emit_line', lambda message, **kwargs: emitted.append(message))
    monkeypatch.setattr(
        module,
        'emit_line',
        lambda message, *, file=None: emitted.append((str(message), file)),
    )
    monkeypatch.setattr(
        module,
        'materialize_slice_branch',
        lambda *args, **kwargs: SliceBranchMaterializationResult(
            branch_name='integration/kernel-convergence-slice-alpha',
            commit_sha='abc123',
            tree_sha='tree123',
            parent_ref='HEAD',
            pathspec_file=pathspec,
        ),
    )
    args = TestNamespace(
        branch='kernel-convergence-slice-alpha',
        pathspec_file=pathspec.as_posix(),
        message='materialize alpha slice',
        body_line=['Body line'],
        parent_ref='HEAD',
    )

    code = module._run(args, current_root=repo)  # noqa: SLF001

    assert code == 0
    rendered = '\n'.join(message for message, _file in emitted)
    assert 'Local slice branch: integration/kernel-convergence-slice-alpha' in rendered
    assert 'Slice commit: abc123' in rendered
    assert 'Slice tree: tree123' in rendered
    assert 'Parent ref: HEAD' in rendered
    assert pathspec.as_posix() in rendered


def test_run_returns_error_code_on_materialization_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'repo_root', lambda: repo)
    monkeypatch.setattr(module, 'resolve_cli_path', _resolve_path)
    monkeypatch.setattr(
        module,
        'materialize_slice_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('boom')),
    )
    args = TestNamespace(
        branch='kernel-convergence-slice-alpha',
        pathspec_file='slice_paths.txt',
        message='materialize alpha slice',
        body_line=[],
        parent_ref='HEAD',
    )

    code = module._run(args, current_root=repo)  # noqa: SLF001

    assert code == 2
    assert 'boom' in capsys.readouterr().err
