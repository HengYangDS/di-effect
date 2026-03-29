"""Tests for scripts.checks.check_doc_size."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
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


def test_render_doc_size_report_includes_hard_and_soft_sections(tmp_path: Path):
    docs_root = tmp_path / 'docs'
    docs_root.mkdir(parents=True, exist_ok=True)
    checker = module._DocSizeChecker(docs_root)  # noqa: SLF001
    checker.checked_files = 3
    checker.errors = [(docs_root / 'architecture' / 'huge.md', 1300)]
    checker.warnings = [(docs_root / 'guides' / 'large.md', 900)]

    report = module._render_doc_size_report(  # noqa: SLF001
        checker,
        fail_on_warnings=False,
        warn_only=False,
    )

    assert 'Documentation size' in report
    assert 'Summary' in report
    assert 'Hard-limit violations' in report
    assert 'Soft-limit warnings' in report
    assert 'architecture/huge.md (1300 lines)' in report
    assert 'guides/large.md (900 lines)' in report


def test_main_emits_error_when_docs_dir_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module.sys, 'argv', ['check_doc_size.py'])
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module.main()

    assert exit_code == 1
    assert messages == [
        'Documentation size error: docs directory not found: {0}.'.format(
            (tmp_path / 'docs').as_posix()
        )
    ]


def test_main_emits_success_when_all_docs_are_within_threshold(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    docs_root.mkdir(parents=True, exist_ok=True)
    (docs_root / 'guide.md').write_text('line\n', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module.sys, 'argv', ['check_doc_size.py'])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [
        'Documentation size passed: all checked documents are within configured size thresholds.'
    ]
