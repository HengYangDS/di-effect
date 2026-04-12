"""Tests for scripts.checks.check_markdown_math_formulas."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_math_formulas


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_validate_formula_flags_escaped_underscore():
    issues = check_markdown_math_formulas._validate_formula(  # noqa: SLF001
        r'r\_t = \frac{pnl}{sigma}',
        rel_path='docs/example.md',
        line_no=12,
    )
    assert any('use _ for subscripts' in issue for issue in issues)


def test_validate_formula_flags_double_escaped_command():
    issues = check_markdown_math_formulas._validate_formula(  # noqa: SLF001
        r'r_t = \\frac{pnl}{sigma}',
        rel_path='docs/example.md',
        line_no=18,
    )
    assert any('remove double escaping' in issue for issue in issues)


def test_validate_formula_flags_unbalanced_brace():
    issues = check_markdown_math_formulas._validate_formula(  # noqa: SLF001
        r'r_t = \frac{pnl}{sigma',
        rel_path='docs/example.md',
        line_no=24,
    )
    assert any('unmatched opening brace' in issue for issue in issues)


def test_validate_formula_accepts_standard_latex():
    issues = check_markdown_math_formulas._validate_formula(  # noqa: SLF001
        r'r_t = \frac{\alpha_t}{\sigma_t}',
        rel_path='docs/example.md',
        line_no=30,
    )
    assert issues == []


def test_scan_math_issues_flags_unclosed_block():
    text = '\n'.join(
        [
            '$$',
            r'r_t = \frac{\alpha_t}{\sigma_t}',
        ]
    )
    issues = check_markdown_math_formulas._scan_math_issues(  # noqa: SLF001
        text,
        'docs/example.md',
    )
    assert any('opening $$ without matching closing $$' in issue for issue in issues)


def test_scan_math_issues_ignores_code_fence():
    text = '\n'.join(
        [
            '```python',
            r"formula = '$$ r\\_t $$'",
            '```',
        ]
    )
    issues = check_markdown_math_formulas._scan_math_issues(  # noqa: SLF001
        text,
        'docs/example.md',
    )
    assert issues == []


def test_run_emits_failure_report_when_math_issues_are_found(monkeypatch, tmp_path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    issues = ['docs/guide.md:12 contains \\_ in math block; use _ for subscripts.']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_math_formulas, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_math_formulas, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_math_formulas,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_math_formulas, 'read_text', lambda *args, **kwargs: '$$\n$$\n'
    )
    monkeypatch.setattr(
        check_markdown_math_formulas, '_scan_math_issues', lambda text, rel_path: issues
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_math_formulas.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Markdown math formulas',
        issues=issues,
        hint='fix malformed $$ blocks and remove formatter-induced escape sequences such as \\\\frac or \\_',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown math formulas'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_math_issues_are_absent(monkeypatch, tmp_path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_markdown_math_formulas, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(check_markdown_math_formulas, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_math_formulas,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_math_formulas, 'read_text', lambda *args, **kwargs: '$$\n$$\n'
    )
    monkeypatch.setattr(
        check_markdown_math_formulas, '_scan_math_issues', lambda text, rel_path: []
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_math_formulas.run(  # type: ignore[misc]
        None,
        paths=[],
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Markdown math formulas passed.']
