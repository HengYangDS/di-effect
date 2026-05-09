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
from typing import Union

from typing_extensions import TypeAlias

from di_effect_tooling.repo.python_ast.pattern_call_rules import AttributeCallIssueRule
from di_effect_tooling.repo.python_ast.pattern_call_rules import PrivateCallWrapperIssueRule
from di_effect_tooling.repo.python_ast.pattern_import_rules import ImportAttributeIssueSpec
from di_effect_tooling.repo.python_ast.pattern_import_rules import ImportFromIssueRule
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain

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
    value = node.value
    return isinstance(value, ast.Constant) and isinstance(value.value, str)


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
