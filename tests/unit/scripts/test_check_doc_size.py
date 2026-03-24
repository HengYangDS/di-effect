"""Tests for scripts.checks.check_doc_size."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_doc_size as module

# ============================================================================
# Tests
# ============================================================================


def test_load_path_exemptions_reads_docs_root_file(tmp_path: Path):
    docs_root = tmp_path / 'docs'
    docs_root.mkdir(parents=True, exist_ok=True)
    (docs_root / module.DOC_SIZE_PATH_EXEMPTIONS_FILENAME).write_text(
        '# comment\narchitecture/huge.md\n',
        encoding='utf-8',
    )

    exemptions = module._load_path_exemptions(docs_root)  # noqa: SLF001

    assert exemptions == {'architecture/huge.md'}


def test_doc_size_checker_skips_paths_listed_in_docs_root_exemptions(tmp_path: Path):
    docs_root = tmp_path / 'docs'
    target = docs_root / 'architecture' / 'huge.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('line\n' * module.HARD_THRESHOLD, encoding='utf-8')
    (docs_root / module.DOC_SIZE_PATH_EXEMPTIONS_FILENAME).write_text(
        'architecture/huge.md\n',
        encoding='utf-8',
    )

    checker = module._DocSizeChecker(docs_root)  # noqa: SLF001
    success = checker.check_all(jobs=1)

    assert success is True
    assert checker.errors == []
    assert checker.warnings == []
