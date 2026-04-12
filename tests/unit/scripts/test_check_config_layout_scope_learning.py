"""Focused tests for config-layout scope and small helper behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.checks import check_config_layout

# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_scope_uses_manifest_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv(check_config_layout.CHANGED_FILES_MANIFEST_ENV, 'manifest.txt')
    monkeypatch.setattr(
        check_config_layout,
        'git_changed_files',
        lambda _root, base, head: [
            '.config/tooling/repo/import_boundary_contracts.toml',
            'scripts/demo.py',
        ],
    )

    result = check_config_layout._resolve_changed_scope(tmp_path)  # noqa: SLF001

    assert result == {'.config/tooling/repo/import_boundary_contracts.toml', 'scripts/demo.py'}


def test_scope_has_python_targets_ignores_config_only_scope() -> None:
    result = check_config_layout._scope_has_python_targets(  # noqa: SLF001
        {'.config/tooling/repo/import_boundary_contracts.toml'},
        scan_dirs=check_config_layout.RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS,
        allowed_files=check_config_layout.RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES,
    )

    assert result is False


def test_check_learning_automation_config_accepts_utf8_toml(tmp_path: Path) -> None:
    automation_dir = tmp_path / '.config' / 'tooling' / 'automation'
    automation_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        automation_dir / 'learning.toml',
        {
            'learning': {
                'allowlist': ['docs.python.org'],
                'sources': ['https://docs.python.org/3/'],
            }
        },
        encoding='utf-8',
    )

    issues = check_config_layout._check_learning_automation_config(tmp_path)  # noqa: SLF001

    assert issues == []
