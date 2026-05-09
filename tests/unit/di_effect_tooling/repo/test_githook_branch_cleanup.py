"""Focused behavior coverage for branch cleanup hook runtime."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from tests._githooks import BRANCH_CLEANUP_ENTRYPOINT_MODULE_PATH
from tests._githooks import GITHOOKS_DIR_PATH
from tests._githooks import load_repo_githook_module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _load_module() -> object:
    """Return the tracked branch-cleanup runtime module."""
    return load_repo_githook_module(
        '_test_branch_cleanup_entrypoint',
        BRANCH_CLEANUP_ENTRYPOINT_MODULE_PATH,
    )


# ============================================================================
# Tests
# ============================================================================


def test_hook_branch_cleanup_delegates_to_workspace_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_module()
    calls = []
    runtime = TestNamespace(
        run_branch_cleanup=lambda root, **kwargs: calls.append((root, kwargs)) or 7
    )
    monkeypatch.setattr(module, 'load_repo_workspace_branch_cleanup_module', lambda: runtime)

    assert module.run_branch_cleanup(quiet_default=True) == 7
    assert calls == [
        (
            module._REPO_ROOT,  # noqa: SLF001
            {
                'dry_run': False,
                'quiet': True,
                'require_protected_branch': True,
            },
        )
    ]


def test_just_git_clean_recipes_use_canonical_workspace_command() -> None:
    justfile = GITHOOKS_DIR_PATH.parent / 'justfile'
    text = justfile.read_text(encoding='utf-8')

    assert 'di-effect repo workspace clean-branches' in text
    assert 'di-effect repo workspace clean-branches --dry-run' in text
    assert 'python .githooks/post-merge' not in text
    assert 'cleanup=run' not in text
    assert 'cleanup=dry-run' not in text


def test_branch_cleanup_hook_namespace_is_entrypoint_only() -> None:
    namespace_path = GITHOOKS_DIR_PATH.parent / BRANCH_CLEANUP_ENTRYPOINT_MODULE_PATH.parent
    tracked = sorted(
        path.name for path in namespace_path.iterdir() if path.is_file() and path.suffix == '.py'
    )

    assert tracked == ['__init__.py', 'entrypoint.py']
