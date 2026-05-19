"""Structured-key AST scanning for semantic identifier review."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.policy import (
    SemanticIdentifierReviewPolicy,
)
from di_effect_tooling.repo.python_ast.patterns import unwrap_subscript_slice
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER_LITERAL_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
_STRUCTURED_KEY_SELECTOR_ATTRIBUTE_NAMES = ('get', 'pop', 'setdefault')
_STRUCTURED_KEY_SELECTOR_FUNCTION_ARG_INDEX = {
    '_event_field': 1,
    '_event_has': 1,
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class StructuredKeyCandidate:
    """One structured key literal that hit a reviewed exact-key or suffix bucket."""

    path: str
    key: str
    line: int
    suffixes: tuple[str, ...] = field(factory=tuple, converter=tuple)
    exact_keys: tuple[str, ...] = field(factory=tuple, converter=tuple)


def collect_structured_key_candidates(
    root: Path,
    targets: Sequence[str],
    policy_view: SemanticIdentifierReviewPolicy,
    *,
    path_in_roots: Callable[[str, tuple[str, ...]], bool],
) -> tuple[dict[tuple[str, str], StructuredKeyCandidate], list[str]]:
    """Collect reviewed structured key suffix and exact-key candidates from target files."""
    candidates: dict[tuple[str, str], StructuredKeyCandidate] = {}
    issues: list[str] = []
    for rel in targets:
        if not (
            path_in_roots(rel, policy_view.structured_key_scan_python_roots)
            or path_in_roots(rel, policy_view.structured_key_exact_scan_python_roots)
        ):
            continue
        path = root / rel
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'))
        except SyntaxError as exc:
            issues.append(
                f'{rel}:{exc.lineno or 1}: unable to parse Python for structured key review'
            )
            continue
        if path_in_roots(rel, policy_view.structured_key_scan_python_roots):
            _collect_structured_key_suffix_candidates(
                candidates,
                path=rel,
                tree=tree,
                policy_view=policy_view,
            )
        if path_in_roots(rel, policy_view.structured_key_exact_scan_python_roots):
            _collect_structured_key_exact_candidates(
                candidates,
                path=rel,
                tree=tree,
                policy_view=policy_view,
            )
    return candidates, issues


def structured_key_issue_detail(candidate: StructuredKeyCandidate) -> str:
    """Return the review-hit detail text for one structured-key candidate."""
    if candidate.suffixes and not candidate.exact_keys:
        return 'unreviewed structured key suffix(es): {}'.format(', '.join(candidate.suffixes))
    if candidate.exact_keys and not candidate.suffixes:
        return 'unreviewed structured key exact key(s): {}'.format(', '.join(candidate.exact_keys))
    buckets = [f'suffix:{suffix}' for suffix in candidate.suffixes]
    buckets.extend(f'exact:{key}' for key in candidate.exact_keys)
    return 'unreviewed structured key review bucket(s): {}'.format(', '.join(buckets))


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_structured_key_suffix_candidates(
    candidates: dict[tuple[str, str], StructuredKeyCandidate],
    *,
    path: str,
    tree: ast.AST,
    policy_view: SemanticIdentifierReviewPolicy,
) -> None:
    for node in ast.walk(tree):
        key_literal = string_literal_value(node)
        if key_literal is None or not _IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
            continue
        suffixes = tuple(
            suffix for suffix in policy_view.structured_key_suffixes if key_literal.endswith(suffix)
        )
        if not suffixes:
            continue
        _merge_structured_key_candidate(
            candidates,
            path=path,
            key=key_literal,
            line=getattr(node, 'lineno', 1),
            suffixes=suffixes,
            exact_keys=(),
        )


def _collect_structured_key_exact_candidates(
    candidates: dict[tuple[str, str], StructuredKeyCandidate],
    *,
    path: str,
    tree: ast.AST,
    policy_view: SemanticIdentifierReviewPolicy,
) -> None:
    for key_literal, line in _iter_structured_key_exact_literals(tree):
        exact_keys = tuple(
            token for token in policy_view.structured_key_exact_keys if key_literal == token
        )
        if not exact_keys:
            continue
        _merge_structured_key_candidate(
            candidates,
            path=path,
            key=key_literal,
            line=line,
            suffixes=(),
            exact_keys=exact_keys,
        )


def _merge_structured_key_candidate(
    candidates: dict[tuple[str, str], StructuredKeyCandidate],
    *,
    path: str,
    key: str,
    line: int,
    suffixes: tuple[str, ...],
    exact_keys: tuple[str, ...],
) -> None:
    candidate_key = (path, key)
    existing = candidates.get(candidate_key)
    if existing is None:
        candidates[candidate_key] = StructuredKeyCandidate(
            path=path,
            key=key,
            line=line,
            suffixes=suffixes,
            exact_keys=exact_keys,
        )
        return
    candidates[candidate_key] = StructuredKeyCandidate(
        path=path,
        key=key,
        line=min(existing.line, line),
        suffixes=tuple(dict.fromkeys(existing.suffixes + suffixes)),
        exact_keys=tuple(dict.fromkeys(existing.exact_keys + exact_keys)),
    )


def _iter_structured_key_exact_literals(tree: ast.AST) -> list[tuple[str, int]]:
    literals: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        literals.extend(_structured_key_exact_literals_for_node(node))
    return literals


def _structured_key_exact_literals_for_node(node: ast.AST) -> list[tuple[str, int]]:
    if isinstance(node, ast.Dict):
        return _literal_items_with_lines(node.keys)
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return _literal_items_with_lines(node.elts)
    if isinstance(node, ast.Subscript):
        return _single_exact_literal(
            _subscript_string_literal(node), line=getattr(node, 'lineno', 1)
        )
    if isinstance(node, ast.Call):
        return _single_exact_literal(
            _structured_key_selector_literal(node),
            line=getattr(node, 'lineno', 1),
        )
    return []


def _literal_items_with_lines(nodes: Sequence[ast.AST | None]) -> list[tuple[str, int]]:
    literals: list[tuple[str, int]] = []
    for node in nodes:
        if node is None:
            continue
        key_literal = string_literal_value(node)
        if key_literal is None or not _IDENTIFIER_LITERAL_RE.fullmatch(key_literal):
            continue
        literals.append((key_literal, getattr(node, 'lineno', 1)))
    return literals


def _single_exact_literal(value: str | None, *, line: int) -> list[tuple[str, int]]:
    if value is None or not _IDENTIFIER_LITERAL_RE.fullmatch(value):
        return []
    return [(value, line)]


def _subscript_string_literal(node: ast.Subscript) -> str | None:
    return string_literal_value(unwrap_subscript_slice(node))


def _structured_key_selector_literal(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Attribute):
        if node.func.attr not in _STRUCTURED_KEY_SELECTOR_ATTRIBUTE_NAMES or not node.args:
            return None
        return string_literal_value(node.args[0])
    if not isinstance(node.func, ast.Name):
        return None
    arg_index = _STRUCTURED_KEY_SELECTOR_FUNCTION_ARG_INDEX.get(node.func.id)
    if arg_index is None or len(node.args) <= arg_index:
        return None
    return string_literal_value(node.args[arg_index])
