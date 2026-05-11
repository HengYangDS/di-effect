"""Definition-docstring policy helpers for module-layout governance.

Responsibility: expose schema-driven definition-docstring requirements and docstring rules.
Usage: sibling module-layout checker code may use these private docstring helpers.
Boundary: pure helpers over AST trees and loaded policy payloads; no implicit policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import io
import tokenize
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.module_layout.policy_parsing import as_definition_docstrings
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.policy_parsing import string_tuple
from di_effect_tooling.repo.module_layout.rules.ast_nodes import decorator_base_name
from di_effect_tooling.repo.module_layout.rules.ast_nodes import is_docstring
from di_effect_tooling.repo.module_layout.rules.constants import DOCSTRING_BLANK_INDEX
from di_effect_tooling.repo.module_layout.rules.constants import DOCSTRING_CLOSING_QUOTES
from di_effect_tooling.repo.module_layout.rules.constants import DOCSTRING_IGNORE_DECORATORS
from di_effect_tooling.repo.module_layout.rules.constants import DOCSTRING_LABELS
from di_effect_tooling.repo.module_layout.rules.constants import DOCSTRING_PRIVATE_REASON_LABELS

# ============================================================================
# Public API
# ============================================================================


def docstring_present(tree: ast.Module) -> bool:
    """Return whether the module-level docstring is present."""
    return ast.get_docstring(tree) is not None


def docstring_quote_violations(
    lines: List[str],
    tree: ast.Module,
    context: str,
) -> List[str]:
    """Return module-docstring quote-placement violations."""
    if context != 'library':
        return []
    node = _module_docstring_node(tree)
    if node is None:
        return []
    span = _module_docstring_token_span('\n'.join(lines))
    if span is None:
        return []
    start, end = span
    if end is None or end <= start:
        return []
    closing_line = lines[end - 1].strip()
    if closing_line not in DOCSTRING_CLOSING_QUOTES:
        return ['Module docstring closing quotes must be on their own line']
    return []


def docstring_format_violations(tree: ast.Module, context: str) -> List[str]:
    """Return module-docstring format violations."""
    if context != 'library':
        return []
    docstring = ast.get_docstring(tree)
    if docstring is None:
        return []
    lines = docstring.splitlines()
    if not lines:
        return ['Module docstring must not be empty']
    issues: List[str] = []
    summary = lines[0].strip()
    issues.extend(_docstring_summary_violations(summary))
    if len(lines) == 1:
        return issues
    issues.extend(_docstring_blank_line_violations(lines))
    label_lines = _docstring_label_lines(lines)
    issues.extend(_docstring_label_violations(label_lines))
    return issues


def private_docstring_reason_violations(
    tree: ast.Module,
    context: str,
    *,
    schema: Optional[dict] = None,
) -> List[str]:
    """Return private-docstring rationale violations."""
    labels = _context_private_multiline_reason_labels(schema, context)
    if not labels:
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not node.name.startswith('_') or _is_docstring_optional(node):
            continue
        docstring = ast.get_docstring(node)
        if docstring is None or len(docstring.splitlines()) <= 1:
            continue
        if _docstring_has_any_section(docstring, labels):
            continue
        reason_labels = _reason_label_phrase(labels)
        issues.append(
            f'Private multi-line docstring for function "{node.name}" must include {reason_labels}; '
            'otherwise collapse it to one line'
        )
    return issues


def function_docstring_violations(tree: ast.Module, context: str, schema: dict) -> List[str]:
    """Return definition-docstring violations for one module."""
    policy = _context_definition_docstrings(schema, context)
    if policy == 'none':
        return []
    issues: List[str] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        name = node.name
        is_private = name.startswith('_')
        if policy == 'public-only' and is_private:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _is_docstring_optional(
            node
        ):
            continue
        if ast.get_docstring(node) is None:
            kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
            access = 'private' if is_private else 'public'
            issues.append(f'Missing docstring for {access} {kind} "{name}"')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _context_definition_docstrings(policy: dict, context: str) -> str:
    spec = context_spec(policy, context)
    if spec is not None:
        token = as_definition_docstrings(spec.get('definition_docstrings'))
        if token is not None:
            return token
    if context == 'library':
        return 'public-only'
    if context in {'test', 'scenario_suite', 'other'}:
        return 'none'
    return 'all'


def _docstring_summary_violations(summary: str) -> List[str]:
    issues: List[str] = []
    if not summary:
        issues.append('Module docstring summary line is required')
    if any(summary.startswith(label) for label in DOCSTRING_LABELS):
        issues.append('Module docstring first line must be a summary, not a label')
    return issues


def _docstring_blank_line_violations(lines: List[str]) -> List[str]:
    blank_indexes = [idx for idx, line in enumerate(lines) if line.strip() == '']
    if blank_indexes and blank_indexes != [DOCSTRING_BLANK_INDEX]:
        return ['Module docstring must use a single blank line after summary']
    return []


def _docstring_label_lines(lines: List[str]) -> List[str]:
    start = 1
    if len(lines) > 1 and lines[1].strip() == '':
        start = 2
    return lines[start:]


def _docstring_label_blocks(
    label_lines: List[str],
) -> List[Tuple[str, Tuple[str, ...]]]:
    blocks: List[Tuple[str, Tuple[str, ...]]] = []
    current_label = ''
    current_lines: List[str] = []
    for raw_line in label_lines:
        stripped = raw_line.strip()
        matched = next(
            (label for label in DOCSTRING_LABELS if stripped.startswith(label)),
            None,
        )
        if matched is not None:
            if current_label:
                blocks.append((current_label, tuple(current_lines)))
            current_label = matched
            current_lines = [stripped[len(matched) :].strip()]
            continue
        if not current_label:
            return []
        current_lines.append(stripped)
    if current_label:
        blocks.append((current_label, tuple(current_lines)))
    return blocks


def _docstring_label_violations(
    label_lines: List[str],
) -> List[str]:
    if not label_lines:
        return ['Module docstring must include Responsibility, Usage, Boundary lines']
    issues: List[str] = []
    blocks = _docstring_label_blocks(label_lines)
    if len(blocks) != len(DOCSTRING_LABELS):
        issues.append('Module docstring must include Responsibility, Usage, Boundary lines')
        return issues
    for expected, (label, content_lines) in zip(DOCSTRING_LABELS, blocks):
        if label != expected:
            issues.append(f'Module docstring line must start with "{expected}"')
            continue
        if not any(line.strip() for line in content_lines):
            issues.append(f'Module docstring line "{expected}" must include content')
    return issues


def _module_docstring_node(tree: ast.Module) -> Optional[ast.Expr]:
    if not tree.body:
        return None
    node = tree.body[0]
    if not is_docstring(node):
        return None
    if not isinstance(node, ast.Expr):
        return None
    return node


def _module_docstring_token_span(source: str) -> Optional[Tuple[int, int]]:
    ignored = {
        tokenize.COMMENT,
        tokenize.DEDENT,
        tokenize.INDENT,
        tokenize.NL,
        tokenize.NEWLINE,
    }
    try:
        for token_info in tokenize.generate_tokens(io.StringIO(source).readline):
            if token_info.type == tokenize.STRING:
                return token_info.start[0], token_info.end[0]
            if token_info.type == tokenize.ENDMARKER:
                return None
            if token_info.type in ignored:
                continue
            return None
    except (IndentationError, tokenize.TokenError):
        return None
    return None


def _context_private_multiline_reason_labels(
    policy: Optional[dict],
    context: str,
) -> Tuple[str, ...]:
    if isinstance(policy, dict):
        spec = context_spec(policy, context)
        if spec is not None:
            labels = string_tuple(spec.get('private_multiline_reason_labels'))
            if labels or 'private_multiline_reason_labels' in spec:
                return labels
    return _fallback_private_multiline_reason_labels(context)


def _fallback_private_multiline_reason_labels(context: str) -> Tuple[str, ...]:
    if context in {'other', 'pytest_plugin', 'scenario_suite', 'test'}:
        return ()
    return DOCSTRING_PRIVATE_REASON_LABELS


def _docstring_has_any_section(docstring: str, labels: Tuple[str, ...]) -> bool:
    for line in docstring.splitlines():
        stripped = line.strip()
        if any(stripped.startswith(label) for label in labels):
            return True
    return False


def _reason_label_phrase(labels: Tuple[str, ...]) -> str:
    quoted = [f'"{label}"' for label in labels]
    if not quoted:
        return ''
    if len(quoted) == 1:
        return quoted[0]
    return '{} or {}'.format(', '.join(quoted[:-1]), quoted[-1])


def _is_docstring_optional(node: ast.AST) -> bool:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    for decorator in node.decorator_list:
        if decorator_base_name(decorator) in DOCSTRING_IGNORE_DECORATORS:
            return True
    return False
