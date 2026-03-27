"""Tests for scripts.checks.check_doc_naming."""

from pathlib import Path

from scripts.checks.check_doc_naming import _validate_naming


def test_validate_naming_allows_readme_exception(tmp_path: Path) -> None:
    path = tmp_path / 'reference' / 'README.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Readme\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []
