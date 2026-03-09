"""Tests for scripts.checks.check_markdown_math_formulas."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_markdown_math_formulas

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
