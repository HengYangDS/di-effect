"""Tests for .githooks/pre-push helpers."""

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


def _load_pre_push_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'pre-push'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('pre_push_hook', str(script_path))
        spec = importlib.util.spec_from_loader('pre_push_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load pre-push hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


pre_push_hook = _load_pre_push_module()

# ============================================================================
# Tests
# ============================================================================


def test_resolve_docker_python_prefers_cached_candidate(monkeypatch, tmp_path: Path):
    seen = []

    def _fake_capture(_root, command):  # noqa: ANN001
        seen.append(list(command))
        return (0, 'Python 3.12.0', '')

    monkeypatch.setattr(pre_push_hook, '_run_in_docker_gate_capture', _fake_capture)
    pre_push_hook._store_cached_docker_python(tmp_path, 'python3')  # noqa: SLF001

    resolved = pre_push_hook._resolve_docker_python(tmp_path)  # noqa: SLF001

    assert resolved == 'python3'
    assert seen[0] == ['python3', '--version']


def test_build_pre_push_steps_disables_integration_steps_in_strict_mode():
    steps = pre_push_hook._build_pre_push_steps(  # noqa: SLF001
        strict_mode=True,
        run_hardening=True,
        template_checks_required=True,
        docker_python='python',
    )

    integration = [step for step in steps if step['group'] == 'integration']

    assert integration
    assert all(step['enabled'] is False for step in integration)
    assert all(step['detail'] == 'strict mode owns semantic validation' for step in integration)


def test_hook_uses_shared_tool_stack_defaults():
    assert pre_push_hook.DOCKER_GATE_PROJECT_NAME == AUTONOMY_COMPOSE_PROJECT_NAME
    assert Path(AUTONOMY_COMPOSE_REL) == pre_push_hook.DOCKER_GATE_COMPOSE_RELATIVE


def test_compose_base_command_uses_canonical_tools_env_file(monkeypatch, tmp_path: Path):
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.example'
    monkeypatch.setattr(pre_push_hook, 'resolve_tools_env_file', lambda _root: env_file)

    command = pre_push_hook._compose_base_command(tmp_path)  # noqa: SLF001

    assert command[:4] == ['docker', 'compose', '--env-file', str(env_file)]


def test_collect_push_changed_files_derives_scope_for_new_branch_push(monkeypatch, tmp_path: Path):
    calls = []

    def _fake_capture(command, *, cwd, env=None):  # noqa: ANN001
        _ = cwd
        _ = env
        calls.append(list(command))
        if command[1:3] == ['symbolic-ref', 'refs/remotes/origin/HEAD']:
            return (0, 'refs/remotes/origin/dev\n', '')
        if command[1:4] == ['merge-base', '--fork-point', 'refs/remotes/origin/dev']:
            return (0, 'abc123\n', '')
        if command[1:3] == ['diff', '--name-only']:
            return (0, 'docs/guide.md\npackages/demo.py\n', '')
        raise AssertionError(command)

    monkeypatch.setattr(pre_push_hook, '_run_capture', _fake_capture)

    changed = pre_push_hook._collect_push_changed_files(  # noqa: SLF001
        tmp_path,
        'refs/heads/feature abc refs/heads/feature {0}\n'.format('0' * 40),
    )

    assert changed == {'docs/guide.md', 'packages/demo.py'}
    assert any(command[1:3] == ['symbolic-ref', 'refs/remotes/origin/HEAD'] for command in calls)
