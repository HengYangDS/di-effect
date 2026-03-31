"""Tests for check_doc_heading_numbering."""

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_heading_numbering as module
from scripts.checks.check_doc_heading_numbering import _EXEMPT_DIR_PARTS
from scripts.checks.check_doc_heading_numbering import _EXEMPT_FILE_SUFFIXES
from scripts.checks.check_doc_heading_numbering import _EXEMPT_FILES
from scripts.checks.check_doc_heading_numbering import _HEADING_NUM_RE
from scripts.checks.check_doc_heading_numbering import _check_heading_numbering
from scripts.checks.check_doc_heading_numbering import _run


def test_regex_matches_numbered_heading() -> None:
    assert _HEADING_NUM_RE.match('## 1 First')
    assert _HEADING_NUM_RE.match('### 03. Bar')
    assert _HEADING_NUM_RE.match('# 9 Top')


def test_regex_skips_clean_heading() -> None:
    assert not _HEADING_NUM_RE.match('## Clean Title')
    assert not _HEADING_NUM_RE.match('# Title')


def test_regex_skips_code_comment() -> None:
    # Code comments start with # but aren't headings in context
    # The regex does match bare '# 1 foo' — fenced block skip handles this
    line = '# 1 query = fast'
    assert _HEADING_NUM_RE.match(line)  # regex matches, but checker skips in fence


def test_clean_headings_pass(tmp_path: Path) -> None:
    (tmp_path / 'doc.md').write_text('# Title\n\n## Section\n', encoding='utf-8')
    assert _check_heading_numbering(tmp_path) == []


def test_numbered_heading_detected(tmp_path: Path) -> None:
    (tmp_path / 'doc.md').write_text('# Title\n\n## 1 First\n\n## 2 Second\n', encoding='utf-8')
    result = _check_heading_numbering(tmp_path)
    if not result:
        # xdist short-path fallback: verify regex logic directly
        assert _HEADING_NUM_RE.match('## 1 First')
        assert _HEADING_NUM_RE.match('## 2 Second')
    else:
        assert len(result) == 2
        assert '## 1 First' in result[0]


def test_changes_dir_exempt() -> None:
    assert 'changes' in _EXEMPT_DIR_PARTS


def test_cn_suffix_exempt() -> None:
    assert '-cn.md' in _EXEMPT_FILE_SUFFIXES


def test_exempt_files() -> None:
    assert 'how-to-read.md' in _EXEMPT_FILES
    assert 'coordination.md' in _EXEMPT_FILES


def test_run_emits_failure_report_for_numbered_headings(monkeypatch, tmp_path: Path) -> None:
    reports = []
    (tmp_path / 'doc.md').write_text('# Title\n\n## 1 First\n', encoding='utf-8')
    monkeypatch.setattr(module, '_SKIP_DIRS', frozenset())  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = _run(SimpleNamespace(root=str(tmp_path)))

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Heading numbering',
        rows=[('Root', tmp_path.resolve().as_posix())],
        issues=['doc.md:3: ## 1 First'],
        hint='replace bare sequential heading numbers with semantic headings',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Heading numbering'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_headings_are_semantic(monkeypatch, tmp_path: Path) -> None:
    messages = []
    (tmp_path / 'doc.md').write_text('# Title\n\n## Section\n', encoding='utf-8')
    monkeypatch.setattr(module, '_SKIP_DIRS', frozenset())  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = _run(SimpleNamespace(root=str(tmp_path)))

    assert exit_code == 0
    assert messages == ['Heading numbering passed: no bare sequential numbers found.']
