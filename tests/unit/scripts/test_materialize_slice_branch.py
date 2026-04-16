"""Tests for scripts.git.materialize_slice_branch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.slice_branch_materialization import SliceBranchMaterializationResult
from scripts.git import materialize_slice_branch as module

# ============================================================================
# Tests
# ============================================================================


def _resolve_path(value: str) -> Path:
    return Path(value)


def test_run_emits_result_fields(monkeypatch, tmp_path) -> None:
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
        'materialize_slice_branch',
        lambda *args, **kwargs: SliceBranchMaterializationResult(
            branch_name='integration/kernel-convergence-slice-alpha',
            commit_sha='abc123',
            tree_sha='tree123',
            parent_ref='HEAD',
            pathspec_file=pathspec,
        ),
    )
    args = SimpleNamespace(
        branch='kernel-convergence-slice-alpha',
        pathspec_file=pathspec.as_posix(),
        message='materialize alpha slice',
        body_line=['Body line'],
        parent_ref='HEAD',
    )

    code = module._run(args, current_root=repo)  # noqa: SLF001

    assert code == 0
    assert emitted == [
        'Local slice branch: integration/kernel-convergence-slice-alpha',
        'Slice commit: abc123',
        'Slice tree: tree123',
        'Parent ref: HEAD',
        'Pathspec file: {0}'.format(pathspec.as_posix()),
    ]


def test_run_returns_error_code_on_materialization_failure(monkeypatch, tmp_path, capsys) -> None:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'repo_root', lambda: repo)
    monkeypatch.setattr(module, 'resolve_cli_path', _resolve_path)
    monkeypatch.setattr(
        module,
        'materialize_slice_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('boom')),
    )
    args = SimpleNamespace(
        branch='kernel-convergence-slice-alpha',
        pathspec_file='slice_paths.txt',
        message='materialize alpha slice',
        body_line=[],
        parent_ref='HEAD',
    )

    code = module._run(args, current_root=repo)  # noqa: SLF001

    assert code == 2
    assert 'boom' in capsys.readouterr().err
