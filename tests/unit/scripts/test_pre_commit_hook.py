"""Tests for .githooks/pre-commit helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Helpers
# ============================================================================


def _load_pre_commit_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'pre-commit'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('pre_commit_hook', str(script_path))
        spec = importlib.util.spec_from_loader('pre_commit_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load pre-commit hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


pre_commit_hook = _load_pre_commit_module()

# ============================================================================
# Tests
# ============================================================================


def test_build_pre_commit_steps_disables_semantic_step_without_staged_paths():
    steps = pre_commit_hook._build_pre_commit_steps(  # noqa: SLF001
        staged_paths=[],
        config_exists=True,
        root_artifact_required=False,
    )

    semantic = next(step for step in steps if step['label'] == 'pre-commit hook stage')

    assert semantic['enabled'] is False
    assert semantic['detail'] == 'no staged files'


def test_build_pre_commit_steps_includes_universal_gate_mirror(monkeypatch):
    monkeypatch.delenv(pre_commit_hook.UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, raising=False)  # noqa: SLF001

    steps = pre_commit_hook._build_pre_commit_steps(  # noqa: SLF001
        staged_paths=['packages/demo.py'],
        config_exists=True,
        root_artifact_required=False,
    )

    mirror = next(step for step in steps if step['label'] == 'universal gate mirror')

    assert mirror['enabled'] is True
    assert mirror['detail'] == 'observe-only semantic routing'


def test_run_universal_gate_mirror_uses_manifest_env(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, *, cwd=None, env=None, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(pre_commit_hook, '_run', _fake_run)

    code = pre_commit_hook._run_universal_gate_mirror(  # noqa: SLF001
        tmp_path,
        host_mode=True,
        stage='commit',
        manifest_rel_path='var/tools/autonomous/cache/pre-commit-changed-files.txt',
    )

    assert code == 0
    assert captured['command'][-4:] == ['--stage', 'commit', '--source', 'hook_pre_commit']
    assert captured['cwd'] == tmp_path
    assert (
        captured['env'][pre_commit_hook.CHANGED_FILES_MANIFEST_ENV]  # noqa: SLF001
        == 'var/tools/autonomous/cache/pre-commit-changed-files.txt'
    )


def test_has_unstaged_overlap_detects_shared_path():
    result = pre_commit_hook._has_unstaged_overlap(  # noqa: SLF001
        staged_paths=['packages/demo.py', 'tests/test_demo.py'],
        unstaged_paths=['docs/guide.md', 'packages/demo.py'],
    )

    assert result is True


def test_has_unstaged_overlap_ignores_disjoint_paths():
    result = pre_commit_hook._has_unstaged_overlap(  # noqa: SLF001
        staged_paths=['packages/demo.py'],
        unstaged_paths=['docs/guide.md'],
    )

    assert result is False


def test_hook_uses_shared_tool_stack_defaults():
    assert pre_commit_hook.DOCKER_GATE_PROJECT_NAME == AUTONOMY_COMPOSE_PROJECT_NAME
    assert Path(AUTONOMY_COMPOSE_REL) == pre_commit_hook.DOCKER_GATE_COMPOSE_RELATIVE


def test_compose_base_command_uses_canonical_tools_env_file(monkeypatch, tmp_path: Path):
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    monkeypatch.setattr(pre_commit_hook, 'resolve_tools_env_file', lambda _root: env_file)

    command = pre_commit_hook._compose_base_command(tmp_path)  # noqa: SLF001

    assert command[:4] == ['docker', 'compose', '--env-file', str(env_file)]


def test_run_pre_commit_with_autofix_falls_back_when_windows_argv_too_long(
    monkeypatch,
    tmp_path,
):
    calls = []

    monkeypatch.setattr(pre_commit_hook, '_unstaged_files', lambda _repo_root: [])
    monkeypatch.setattr(pre_commit_hook, '_env_int', lambda *_a, **_kw: 0)

    def fake_run_pre_commit(repo_root, *, host_mode, manifest_rel_path=None, target_paths=None):
        calls.append(list(target_paths or []))
        if target_paths:
            exc = OSError('argv too long')
            exc.winerror = 206
            raise exc
        return 0

    monkeypatch.setattr(pre_commit_hook, '_run_pre_commit', fake_run_pre_commit)

    result = pre_commit_hook._run_pre_commit_with_autofix(  # noqa: SLF001
        tmp_path,
        host_mode=False,
        staged_paths=['pkg/a.py', 'pkg/b.py'],
        manifest_rel_path=None,
    )

    assert result == 0
    assert calls == [['pkg/a.py', 'pkg/b.py'], []]


def test_build_pre_commit_env_skips_expensive_semantic_hooks_by_default(monkeypatch):
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_SKIP_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_ENFORCE_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001
    monkeypatch.delenv(pre_commit_hook.PRE_COMMIT_SKIP_DOC_HEAVY_ENV, raising=False)  # noqa: SLF001

    env = pre_commit_hook._build_pre_commit_env()  # noqa: SLF001
    skipped = set(str(env['SKIP']).split(','))

    assert {'pydoclint', 'mypy', 'ty'} <= skipped
    assert {'check-package-data-layout', 'run-package-metadata-policy'} <= skipped
