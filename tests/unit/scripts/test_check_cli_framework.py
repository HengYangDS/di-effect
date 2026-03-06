"""Tests for scripts.checks.check_cli_framework."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_cli_framework as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_path_matches_prefix_accepts_exact_and_nested():
    assert module._path_matches_prefix('scripts', 'scripts')  # noqa: SLF001
    assert module._path_matches_prefix('scripts/check.py', 'scripts')  # noqa: SLF001
    assert not module._path_matches_prefix('scripts_extra/check.py', 'scripts')  # noqa: SLF001


def test_scan_files_flags_direct_click_import_in_enforced_prefix(tmp_path: Path):
    root = tmp_path
    target = root / 'packages' / 'di-effect-cli' / 'doctor.py'
    _write(target, 'import click\n')
    violations = module._scan_files(root, [target])  # noqa: SLF001
    assert violations == [
        ('packages/di-effect-cli/doctor.py', 1, 'direct click import: import click')
    ]


def test_scan_files_allows_click_import_outside_enforced_prefix(tmp_path: Path):
    root = tmp_path
    target = root / 'packages' / 'di-effect-tooling' / 'runtime.py'
    _write(target, 'import click\n')
    violations = module._scan_files(root, [target])  # noqa: SLF001
    assert violations == []
