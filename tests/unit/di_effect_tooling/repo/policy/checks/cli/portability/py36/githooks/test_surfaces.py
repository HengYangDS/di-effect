"""Tests for `.githooks` handling in di_effect_tooling.repo.policy.checks.cli.portability.py36."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.portability.py36 as module
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT

# ============================================================================
# Private Helpers
# ============================================================================


def _write(root: Path, rel_path: Path, content: str) -> Path:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_normalize_changed_paths_preserves_dot_prefixed_githooks_root() -> None:
    normalized = module._normalize_changed_paths(  # noqa: SLF001
        [
            PRE_COMMIT_ENTRYPOINT_TEXT,
            './packages/di-effect-tooling/src/di_effect_tooling/repo/commands/check_demo.py',
            '.\\packages\\demo\\check_demo.py',
        ]
    )

    assert normalized == [
        PRE_COMMIT_ENTRYPOINT_TEXT,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/check_demo.py',
        'packages/demo/check_demo.py',
    ]


def test_iter_python_files_scans_extensionless_githook_entrypoints_by_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hook_path = _write(
        tmp_path,
        PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from typing import Optional\n'
        '\n'
        'def main(value: Optional[str] = None) -> int:\n'
        '    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert hook_path in candidates


def test_iter_python_files_includes_explicit_githook_entrypoint_paths(tmp_path: Path) -> None:
    hook_path = _write(
        tmp_path,
        PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from typing import Optional\n'
        '\n'
        'def main(value: Optional[str] = None) -> int:\n'
        '    return 0\n',
    )

    candidates = module._iter_python_files(tmp_path, paths=[hook_path])  # noqa: SLF001

    assert candidates == [hook_path.resolve()]


def test_iter_python_files_changed_only_includes_extensionless_githook_entrypoints(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hook_path = _write(
        tmp_path,
        PRE_COMMIT_ENTRYPOINT_PATH,
        '#!/usr/bin/env python\n'
        'from typing import Optional\n'
        '\n'
        'def main(value: Optional[str] = None) -> int:\n'
        '    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_changed_paths',
        lambda *_args, **_kwargs: [PRE_COMMIT_ENTRYPOINT_TEXT],  # noqa: SLF001
    )

    candidates = module._iter_python_files(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
    )

    assert candidates == [hook_path.resolve()]


def test_is_excluded_uses_repo_relative_path_semantics(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'PY36_COMPAT_EXCLUDE_GLOBS', ('pkg/*',))

    assert module._is_excluded('pkg/demo.py')  # noqa: SLF001
    assert not module._is_excluded('pkg/nested/demo.py')  # noqa: SLF001

    monkeypatch.setattr(module, 'PY36_COMPAT_EXCLUDE_GLOBS', ('pkg/**/*.py',))

    assert module._is_excluded('pkg/nested/demo.py')  # noqa: SLF001
