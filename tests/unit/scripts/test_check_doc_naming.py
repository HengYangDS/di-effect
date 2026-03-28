"""Tests for scripts.checks.check_doc_naming."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_doc_naming as module
from scripts.checks.check_doc_naming import _validate_naming

# ============================================================================
# Tests
# ============================================================================


def test_validate_naming_allows_readme_exception(tmp_path: Path) -> None:
    path = tmp_path / 'reference' / 'README.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Readme\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_naming_allows_changelog_exception(tmp_path: Path) -> None:
    path = tmp_path / 'operations' / 'release' / 'CHANGELOG.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Changelog\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_convention_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'README.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'DOCS_CONVENTION_FILES', ('README.md', 'CHANGELOG.md'))

    errors = module._validate_convention_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured docs convention filename not found under {0}: CHANGELOG.md'.format(
            tmp_path.as_posix()
        )
    ]


def test_validate_ordered_dir_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'overview.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'ORDERED_DIRS', {'series'})

    errors = module._validate_ordered_dir_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured ordered dir not found under {0}: series'.format(tmp_path.as_posix())
    ]


def test_validate_exempt_dir_inventory_flags_stale_exception(monkeypatch, tmp_path: Path) -> None:
    generated = tmp_path / '_generated'
    generated.mkdir(parents=True, exist_ok=True)
    (generated / 'index.md').write_text('# Generated\n', encoding='utf-8')
    monkeypatch.setattr(module, 'EXEMPT_DIRS', {'_generated', '_legacy'})

    errors = module._validate_exempt_dir_inventory(tmp_path, repo=tmp_path)  # noqa: SLF001

    assert errors == [
        'Configured exempt dir not found under {0}: _legacy'.format(tmp_path.as_posix())
    ]
