"""Tests for module-layout normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.layout.module_layout as check_module_layout
from di_effect_tooling.repo.module_layout.normalization.control import normalize_module_layout_file
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _schema() -> dict:
    return check_module_layout.runtime_load_schema(check_module_layout.SCHEMA_PATH)


# ============================================================================
# Tests
# ============================================================================


def test_normalize_package_boundary_hardens_legacy_docstring(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'packages' / 'demo' / '_runtime' / '__init__.py',
        '"""demo package namespace."""\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        {},
        'package_boundary',
        True,
    )

    text = target.read_text(encoding='utf-8')
    assert changed is True
    assert issues == []
    assert text == ''
    assert '__all__' not in text


def test_normalize_package_boundary_leaves_runtime_body_to_boundary_gate(
    tmp_path: Path,
) -> None:
    target = write_text_fixture(
        tmp_path / 'packages' / 'demo' / '__init__.py',
        '"""demo package namespace."""\n\nfrom .api import run\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        {},
        'package_boundary',
        True,
    )

    assert changed is False
    assert issues == []
    assert 'from .api import run' in target.read_text(encoding='utf-8')


def test_normalize_golden_corpus_preserves_import_and_state_spacing(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'golden.py',
        '"""Golden module-layout normalization corpus."""\n\n# ============================================================================\n# Imports\n# ============================================================================\n\nfrom typing import TypeVar\n\nfrom typing_extensions import Protocol\n\nfrom attrs import frozen\n\n# ============================================================================\n# Types and Constants\n# ============================================================================\n\nNameT = TypeVar("NameT")\n\n\n@frozen\nclass _Defaults:\n    """Default option values."""\n\n    enabled: bool = True\n_DEFAULTS = _Defaults()\n\n# ============================================================================\n# Public API\n# ============================================================================\n\n\nclass Named(Protocol):\n    """Named protocol."""\n\n    name: str'
        '\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        {},
        'library',
        False,
    )

    assert changed is False
    assert issues == []


def test_rebuild_test_fixture_moves_public_helpers_to_public_api(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'tests' / '_helpers.py',
        '"""Shared test helpers."""\n\n# ============================================================================\n# Private Helpers\n# ============================================================================\n\n\ndef _private_helper() -> int:\n    return 1\n\n\ndef public_helper() -> int:\n    return _private_helper()'
        '\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        _schema(),
        'test_fixture',
        True,
        rebuild=True,
    )

    text = target.read_text(encoding='utf-8')
    assert changed is True
    assert issues == []
    assert '# Public API' in text
    assert text.index('def public_helper') < text.index('# Private Helpers')
    assert text.index('def _private_helper') > text.index('# Private Helpers')


def test_rebuild_test_fixture_emits_ruff_stable_top_level_spacing(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'tests' / 'unit' / 'pkg' / '_fixtures.py',
        '"""Shared test fixtures."""\nfrom pathlib import Path\n\nfrom tests._namespace import TestNamespace\n\ndef public_one() -> int:\n    return 1\ndef public_two() -> int:\n    return 2'
        '\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        _schema(),
        'test_fixture',
        True,
        rebuild=True,
    )

    text = target.read_text(encoding='utf-8')
    changed_again, issues_again = normalize_module_layout_file(
        tmp_path,
        target,
        _schema(),
        'test_fixture',
        False,
        rebuild=True,
    )

    assert changed is True
    assert issues == []
    assert 'from pathlib import Path\n\nfrom tests._namespace import TestNamespace\n' in text
    assert '\n    return 1\n\n\ndef public_two() -> int:\n' in text
    assert changed_again is False
    assert issues_again == []


def test_normalize_preserves_ruff_owned_spacing_after_layout_pass(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'cycle.py',
        '"""Cycle-stability corpus."""\n\n# ============================================================================\n# Imports\n# ============================================================================\n\nimport os\nimport pytest\nfrom di_effect_core.runtime import identity\n\n# ============================================================================\n# Public API\n# ============================================================================\n\n\ndef first() -> int:\n    """Return first."""\n    return identity(1)\ndef second() -> int:\n    """Return second."""\n    return len(os.name) + len(pytest.__name__)'
        '\n',
    )

    changed, issues = normalize_module_layout_file(
        tmp_path,
        target,
        {},
        'library',
        True,
    )
    assert issues == []

    ruff_isort_text = target.read_text(encoding='utf-8').replace(
        'import os\nimport pytest\nfrom di_effect_core.runtime import identity',
        'import os\n\nimport pytest\n\nfrom di_effect_core.runtime import identity',
    )
    ruff_isort_text = ruff_isort_text.replace(
        '    return identity(1)\ndef second() -> int:',
        '    return identity(1)\n\n\ndef second() -> int:',
    )
    target.write_text(ruff_isort_text, encoding='utf-8')

    changed_after_formatter, formatter_issues = normalize_module_layout_file(
        tmp_path,
        target,
        {},
        'library',
        False,
    )

    assert changed is False
    assert changed_after_formatter is False
    assert formatter_issues == []
