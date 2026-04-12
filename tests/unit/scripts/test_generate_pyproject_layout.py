"""Tests for scripts.generate.generate_pyproject_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.generate import generate_pyproject_layout as module

# ============================================================================
# Helpers
# ============================================================================


def _write_package(tmp_path: Path, directory_name: str, package_name: str) -> Path:
    """Write one minimal package pyproject for layout generation tests."""
    package_dir = tmp_path / 'packages' / directory_name
    package_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        package_dir / 'pyproject.toml',
        {'project': {'name': package_name, 'version': '0.1.0'}},
    )
    return package_dir / 'pyproject.toml'


# ============================================================================
# Tests
# ============================================================================


def test_iter_targets_accepts_canonical_name_for_directory_alias(tmp_path: Path) -> None:
    _write_package(tmp_path, 'compat-local', 'di-effect-compat')

    targets = list(module._iter_targets(tmp_path, ['di-effect-compat']))  # noqa: SLF001

    assert targets == [tmp_path / 'packages' / 'compat-local' / 'pyproject.toml']


def test_iter_targets_raises_for_unknown_package(tmp_path: Path) -> None:
    _write_package(tmp_path, 'di-effect-core', 'di-effect-core')

    with pytest.raises(ValueError, match=r'Unknown package\(s\): missing-package'):
        list(module._iter_targets(tmp_path, ['missing-package']))  # noqa: SLF001
