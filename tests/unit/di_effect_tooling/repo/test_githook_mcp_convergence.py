"""Focused coverage for post-checkout repo-local MCP convergence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from tests._githooks import load_repo_githook_module

# ============================================================================
# Test Data
# ============================================================================

_CONVERGENCE_MODULE_PATH = Path('.githooks/_hook/worktree/convergence.py')

# ============================================================================
# Tests
# ============================================================================


def test_post_checkout_mcp_convergence_skips_when_targets_are_absent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = load_repo_githook_module(
        '_test_post_checkout_mcp_convergence_absent',
        _CONVERGENCE_MODULE_PATH,
    )

    class _LocalClients:
        @staticmethod
        def repo_local_config_paths(*, root: Path) -> tuple:
            return (root / '.ai' / 'mcp' / 'mcp.json',)

        @staticmethod
        def inspect_repo_local_configs(**_kwargs: object) -> dict:
            raise AssertionError('unexpected MCP inspection for absent repo-local targets')

    monkeypatch.setattr(module, '_load_repo_local_mcp_clients_module', lambda: _LocalClients)

    warnings = []
    module._sync_repo_local_mcp_after_checkout(  # noqa: SLF001
        tmp_path,
        emit_warning=warnings.append,
    )

    assert warnings == []


def test_post_checkout_mcp_convergence_repairs_existing_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = load_repo_githook_module(
        '_test_post_checkout_mcp_convergence_present',
        _CONVERGENCE_MODULE_PATH,
    )
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    target.parent.mkdir(parents=True)
    target.write_text('{}\n', encoding='utf-8')
    calls = []

    class _LocalClients:
        @staticmethod
        def authoritative_repo_local_profile() -> str:
            return 'agentic-memory'

        @staticmethod
        def repo_local_config_paths(*, root: Path) -> tuple:
            return (root / '.ai' / 'mcp' / 'mcp.json',)

        @staticmethod
        def inspect_repo_local_configs(**kwargs: object) -> dict:
            calls.append(('inspect', kwargs))
            return {'profile': 'agentic-memory', 'repair_required': True}

        @staticmethod
        def sync_repo_local_configs(**kwargs: object) -> dict:
            calls.append(('sync', kwargs))
            return {'error': ''}

    monkeypatch.setattr(module, '_load_repo_local_mcp_clients_module', lambda: _LocalClients)

    module._sync_repo_local_mcp_after_checkout(  # noqa: SLF001
        tmp_path,
        emit_warning=lambda message: calls.append(('warning', message)),
    )

    assert calls == [
        (
            'inspect',
            {
                'root': tmp_path,
                'profile': 'agentic-memory',
                'python_cmd': module.sys.executable,
                'ensure_venv_flag': False,
            },
        ),
        (
            'sync',
            {
                'root': tmp_path,
                'check': False,
                'profile': 'agentic-memory',
                'python_cmd': module.sys.executable,
                'ensure_venv_flag': False,
            },
        ),
    ]
