"""Tests for module docstring template rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from scripts.checks import check_module_layout

# ============================================================================
# Helpers
# ============================================================================


def _issues_for_docstring(docstring: str, context: str = 'library') -> List[str]:
    """Return issues for docstring."""
    code = f'"""{docstring}"""\n\nVALUE = 1'
    tree = ast.parse(code)
    return check_module_layout._docstring_format_violations(tree, context)


def _quote_issues(doc_literal: str, context: str = 'library') -> List[str]:
    """Return quote issues."""
    code = f'{doc_literal}\n\nVALUE = 1'
    tree = ast.parse(code)
    return check_module_layout._docstring_quote_violations(code.splitlines(), tree, context)


def _private_docstring_issues(code: str, context: str = 'library') -> List[str]:
    """Return private docstring issues."""
    tree = ast.parse(code)
    return check_module_layout._private_docstring_reason_violations(tree, context)


# ============================================================================
# Tests
# ============================================================================


def test_docstring_template_allows_blank_line():
    doc = 'Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z.'
    assert _issues_for_docstring(doc) == []


def test_docstring_template_allows_no_blank_line():
    doc = 'Module summary.\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z.'
    assert _issues_for_docstring(doc) == []


def test_docstring_template_requires_labels():
    doc = 'Module summary.\n\nUsage: Use for Y.\nBoundary: No Z.'
    issues = _issues_for_docstring(doc)
    assert any('Responsibility' in issue for issue in issues)


def test_docstring_template_rejects_extra_blank_lines():
    doc = 'Module summary.\n\nResponsibility: Own X.\n\nUsage: Use for Y.\nBoundary: No Z.'
    issues = _issues_for_docstring(doc)
    assert any('blank line' in issue for issue in issues)


def test_docstring_template_skips_non_library_context():
    doc = 'Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z.'
    assert _issues_for_docstring(doc, context='test') == []


def test_is_docstring_accepts_legacy_ast_str_nodes():
    class Str(object):
        def __init__(self, value: str):
            self.s = value

    node = ast.Expr(value=Str('legacy'))
    assert check_module_layout._is_docstring(node) is True  # noqa: SLF001


def test_docstring_template_requires_closing_quotes_on_new_line():
    doc = '"""Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z."""'
    issues = _quote_issues(doc)
    assert any('closing quotes' in issue for issue in issues)


def test_docstring_template_allows_closing_quotes_on_new_line():
    doc = '"""Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z.\n"""'
    assert _quote_issues(doc) == []


def test_docstring_template_detects_py37_expr_lineno_behavior():
    code = '"""Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z."""\n\nVALUE = 1'
    tree = ast.parse(code)
    node = tree.body[0]
    assert isinstance(node, ast.Expr)
    value = node.value
    node.lineno = 5
    if hasattr(node, 'end_lineno'):
        node.end_lineno = None
    if hasattr(value, 'lineno'):
        value.lineno = 5
    if hasattr(value, 'end_lineno'):
        value.end_lineno = None

    issues = check_module_layout._docstring_quote_violations(  # noqa: SLF001
        code.splitlines(),
        tree,
        'library',
    )

    assert any('closing quotes' in issue for issue in issues)


def test_docstring_template_detects_quotes_when_ast_starts_on_opening_line():
    code = '"""Module summary.\n\nResponsibility: Own X.\nUsage: Use for Y.\nBoundary: No Z."""\n\nVALUE = 1'
    tree = ast.parse(code)
    node = tree.body[0]
    assert isinstance(node, ast.Expr)
    value = node.value
    node.lineno = 1
    if hasattr(node, 'end_lineno'):
        node.end_lineno = None
    if hasattr(value, 'lineno'):
        value.lineno = 1
    if hasattr(value, 'end_lineno'):
        value.end_lineno = None

    issues = check_module_layout._docstring_quote_violations(  # noqa: SLF001
        code.splitlines(),
        tree,
        'library',
    )

    assert any('closing quotes' in issue for issue in issues)


def test_private_multiline_docstring_allows_standard_sections():
    code = '''\
def _helper(value):
    """Summary.

    Args:
        value: Something.
    """
    return value
'''
    assert _private_docstring_issues(code) == []


def test_private_multiline_docstring_allows_notes():
    code = '''\
def _helper():
    """Summary.

    Notes:
        Explains why this helper exists.
    """
    return None
'''
    assert _private_docstring_issues(code) == []


def test_private_multiline_docstring_allows_raises():
    code = '''\
def _helper(value):
    """Summary.

    Raises:
        ValueError: When value is invalid.
    """
    if value:
        raise ValueError('bad')
    return None
'''
    assert _private_docstring_issues(code) == []


def test_private_docstring_rule_skips_test_context():
    code = '''\
def _helper(value):
    """Summary.

    Args:
        value: Something.
    """
    return value
'''
    assert _private_docstring_issues(code, context='test') == []
