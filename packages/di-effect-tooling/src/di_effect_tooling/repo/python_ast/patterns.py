"""Shared Python AST issue-pattern helpers.

Responsibility: Provide reusable AST issue scanners for common import, attribute-call, and trivial private-wrapper patterns.
Usage: Import from proof checks that keep policy tables and diagnostics local.
Boundary: Pure AST analysis only; no filesystem, policy loading, or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import AbstractSet
from typing import Callable
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from typing_extensions import TypeAlias

from di_effect_tooling.repo.python_ast.pattern_call_rules import AttributeCallIssueRule
from di_effect_tooling.repo.python_ast.pattern_call_rules import PrivateCallWrapperIssueRule
from di_effect_tooling.repo.python_ast.pattern_import_rules import ImportAttributeIssueSpec
from di_effect_tooling.repo.python_ast.pattern_import_rules import ImportFromIssueRule
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

PatternIssueRule: TypeAlias = Union[
    'ImportFromIssueRule',
    'AttributeCallIssueRule',
    'PrivateCallWrapperIssueRule',
]

# ============================================================================
# Public API
# ============================================================================


def build_import_attribute_issue_rules(
    *,
    module: str,
    module_aliases: AbstractSet[str],
    specs: Iterable[ImportAttributeIssueSpec],
) -> List['PatternIssueRule']:
    """Build ordered import-plus-attribute issue rules for one module family."""
    rules: List[PatternIssueRule] = []
    for spec in specs:
        rules.extend(
            [
                ImportFromIssueRule(
                    module=module,
                    symbol=spec.symbol,
                    issue_label=spec.import_issue_label,
                ),
                AttributeCallIssueRule(
                    attribute_name=spec.symbol,
                    module_aliases=module_aliases,
                    issue_label=spec.attribute_issue_label,
                ),
            ]
        )
    return rules


def bind_direct_or_attribute_helper_name_resolver(
    *,
    function_aliases: Mapping[str, str],
    module_aliases: AbstractSet[str],
    allowed_attribute_names: AbstractSet[str],
) -> Callable[[ast.AST], Optional[str]]:
    """Bind one helper-name resolver for direct-name or module-attribute calls."""

    def _resolve(node: ast.AST) -> Optional[str]:
        if not isinstance(node, ast.Call):
            return None
        func = node.func
        if isinstance(func, ast.Name):
            return function_aliases.get(str(func.id or '').strip())
        if not isinstance(func, ast.Attribute):
            return None
        helper_name = str(func.attr or '').strip()
        if helper_name not in allowed_attribute_names:
            return None
        if attribute_chain(func.value) not in module_aliases:
            return None
        return helper_name

    return _resolve


def collect_pattern_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    rules: Iterable['PatternIssueRule'],
) -> List[str]:
    """Collect issues by applying one ordered sequence of AST pattern rules."""
    issues: List[str] = []
    for rule in rules:
        if isinstance(rule, ImportFromIssueRule):
            issues.extend(_collect_import_from_rule_issues(tree, rel_path, rule=rule))
            continue
        if isinstance(rule, AttributeCallIssueRule):
            issues.extend(_collect_attribute_call_rule_issues(tree, rel_path, rule=rule))
            continue
        issues.extend(_collect_private_wrapper_rule_issues(tree, rel_path, rule=rule))
    return issues


def is_docstring_expr(node: ast.AST) -> bool:
    """Return whether one AST node is a module/class/function docstring expression."""
    if not isinstance(node, ast.Expr):
        return False
    return string_literal_value(node.value) is not None


def unwrap_subscript_slice(node: ast.Subscript) -> ast.AST:
    """Return a subscript slice expression across Python 3.8/3.9 AST shape drift."""
    index_type = getattr(ast, 'Index', None)
    if index_type is not None and isinstance(node.slice, index_type):
        value = getattr(node.slice, 'value', node.slice)
        return value if isinstance(value, ast.AST) else node.slice
    return node.slice


def top_level_statement_spans(
    body: Sequence[ast.stmt],
    total_lines: int,
    *,
    initial_cursor: int = 0,
) -> List[Tuple[ast.stmt, int, int]]:
    """Return source-line spans for top-level statements across pre-3.8 AST shapes."""
    spans: List[Tuple[ast.stmt, int, int]] = []
    cursor = max(0, initial_cursor)
    for index, node in enumerate(body):
        start = getattr(node, 'lineno', None)
        if start is None:
            continue
        fallback_end = _fallback_top_level_end_line(body, index, total_lines)
        end = int(getattr(node, 'end_lineno', None) or fallback_end)
        start_index = max(0, min(cursor, int(start) - 1))
        end_index = min(max(end, start_index + 1), total_lines)
        spans.append((node, start_index, end_index))
        cursor = end_index
    return spans


def source_segment(source: str, node: ast.AST) -> str:
    """Return source for one AST node when available on old and new interpreters."""
    get_source_segment = getattr(ast, 'get_source_segment', None)
    if get_source_segment is not None:
        try:
            segment = get_source_segment(source, node)
        except (TypeError, ValueError):
            segment = None
        if segment is not None:
            return segment
    return _fallback_source_segment(source, node)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_import_from_rule_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    rule: ImportFromIssueRule,
) -> Iterable[str]:
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != rule.module:
            continue
        for alias in node.names:
            if str(alias.name or '').strip() != rule.symbol:
                continue
            yield _format_issue(rel_path, lineno=node.lineno, issue_label=rule.issue_label)


def _collect_attribute_call_rule_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    rule: AttributeCallIssueRule,
) -> Iterable[str]:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if str(func.attr or '').strip() != rule.attribute_name:
            continue
        if attribute_chain(func.value) not in rule.module_aliases:
            continue
        yield _format_issue(rel_path, lineno=node.lineno, issue_label=rule.issue_label)


def _collect_private_wrapper_rule_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    rule: PrivateCallWrapperIssueRule,
) -> Iterable[str]:
    for node in ast.walk(tree):
        forward_call = _private_wrapper_forward_call(node)
        if forward_call is None:
            continue
        helper_name = rule.helper_name_resolver(forward_call)
        if helper_name is None:
            continue
        yield _format_issue(
            rel_path,
            lineno=int(getattr(node, 'lineno', 1)),
            issue_label=rule.issue_label_builder(helper_name),
        )


def _private_wrapper_forward_call(node: ast.AST) -> Optional[ast.AST]:
    if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
        return None
    if not str(node.name or '').strip().startswith('_'):
        return None
    body = _function_body_without_docstring(node)
    if len(body) != 1:
        return None
    statement = body[0]
    if isinstance(statement, (ast.Expr, ast.Return)):
        return statement.value
    return None


def _function_body_without_docstring(node: ast.AST) -> List[ast.stmt]:
    if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
        return []
    body = list(node.body)
    if not body:
        return body
    first = body[0]
    if not is_docstring_expr(first):
        return body
    return body[1:]


def _format_issue(rel_path: str, *, lineno: int, issue_label: str) -> str:
    return f'{rel_path}:{lineno}: {issue_label}'


def _fallback_top_level_end_line(
    body: Sequence[ast.stmt],
    index: int,
    total_lines: int,
) -> int:
    for next_node in body[index + 1 :]:
        next_start = getattr(next_node, 'lineno', None)
        if next_start is not None:
            return max(1, int(next_start) - 1)
    return total_lines


def _fallback_source_segment(source: str, node: ast.AST) -> str:
    lineno = getattr(node, 'lineno', None)
    if lineno is None:
        return ''
    lines = source.splitlines()
    if not lines:
        return ''
    start = max(0, int(lineno) - 1)
    end_lineno = getattr(node, 'end_lineno', None)
    if end_lineno is not None:
        return '\n'.join(lines[start : int(end_lineno)])

    base_indent = _line_indent(lines[start])
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if line.strip() and _line_indent(line) <= base_indent:
            break
        end += 1
    return '\n'.join(lines[start:end])


def _line_indent(line: str) -> int:
    return len(line) - len(line.lstrip(' \t'))
