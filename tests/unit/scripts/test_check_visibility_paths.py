"""Tests for scripts.checks.check_visibility_paths."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_visibility_paths as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_violations_flags_cross_package_private_import(tmp_path: Path):
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    stdlib_root = tmp_path / 'packages' / 'di-effect-stdlib' / 'src' / 'di_effect_stdlib'
    file_path = core_root / 'service.py'
    _write(file_path, 'from di_effect_stdlib._private.module import value\n')
    module_roots = {
        'di_effect_core': core_root,
        'di_effect_stdlib': stdlib_root,
    }
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert len(violations) == 1
    assert 'private import from di_effect_stdlib' in violations[0][1][0]


def test_collect_violations_skips_same_package_private_import(tmp_path: Path):
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    file_path = core_root / 'service.py'
    _write(file_path, 'from di_effect_core._internal.module import value\n')
    module_roots = {'di_effect_core': core_root}
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert violations == []


def test_collect_violations_reports_parse_error(tmp_path: Path):
    core_root = tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'
    stdlib_root = tmp_path / 'packages' / 'di-effect-stdlib' / 'src' / 'di_effect_stdlib'
    file_path = core_root / 'broken.py'
    _write(file_path, 'from di_effect_stdlib._private import (\n')
    module_roots = {
        'di_effect_core': core_root,
        'di_effect_stdlib': stdlib_root,
    }
    violations = module._collect_violations(module_roots, [file_path])  # noqa: SLF001
    assert len(violations) == 1
    assert violations[0][1][0].startswith('Parse error:')
