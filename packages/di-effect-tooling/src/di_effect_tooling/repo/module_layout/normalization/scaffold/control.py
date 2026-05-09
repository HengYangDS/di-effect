"""Module-layout scaffold control helpers.

Responsibility: rebuild canonical section partitions from one AST when divider scaffolding is needed.
Usage: import from module-layout normalization control.
Boundary: scaffold control only; classification and node predicates stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.module_layout.context.sections import helper_section_for_context
from di_effect_tooling.repo.module_layout.normalization.scaffold.classification import (
    classify_scaffold_node,
)
from di_effect_tooling.repo.module_layout.normalization.sections.partition import (
    strip_divider_artifacts,
)
from di_effect_tooling.repo.module_layout.policy_parsing import context_spec
from di_effect_tooling.repo.module_layout.rules.ast_nodes import is_docstring
from di_effect_tooling.repo.module_layout.rules.bootstrap import is_bootstrap_statement
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_guard_span
from di_effect_tooling.repo.module_layout.rules.definitions import _definition_time_private_names

# ============================================================================
# Public API
# ============================================================================


def scaffold_sections(
    lines: List[str],
    tree: ast.Module,
    schema: dict,
    context: str,
    *,
    allowed_calls: Sequence[str] = (),
) -> Optional[Tuple[List[str], List[Tuple[str, List[str]]], List[str]]]:
    """Return bootstrapped sections for one divider-free or rebuilt module when possible."""
    body = _body_nodes(tree)
    if not body:
        return None
    scaffold_context = _scaffold_context(
        schema=schema,
        context=context,
        body=body,
        allowed_calls=allowed_calls,
    )
    if scaffold_context is None:
        return None

    first_body_line = min(getattr(node, 'lineno', 1) for node in body)
    prefix = strip_divider_artifacts(lines[: first_body_line - 1])

    sections: List[Tuple[str, List[str]]] = []
    cursor = first_body_line - 1
    for node in body:
        start = getattr(node, 'lineno', None)
        end = getattr(node, 'end_lineno', start)
        if start is None or end is None:
            continue
        start_index = min(cursor, start - 1)
        cursor = end
        section_name = classify_scaffold_node(
            node,
            context=context,
            order=scaffold_context.order,
            helper_section=scaffold_context.helper_section,
            first_def_line=scaffold_context.first_def_line,
            main_guard_start=scaffold_context.main_guard_start,
            bootstrap_end_line=scaffold_context.bootstrap_end_line,
            allowed_calls=scaffold_context.allowed_call_names,
            definition_time_private_names=scaffold_context.definition_time_private_names,
        )
        if section_name is None:
            continue
        content = strip_divider_artifacts(
            lines[start_index:end],
            strip_edges=section_name != 'Imports',
        )
        _append_scaffolded_section(sections, section_name, content)

    suffix = strip_divider_artifacts(lines[cursor:])
    return prefix, sections, suffix


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ScaffoldContext:
    """Resolved scaffold classification context."""

    order: Tuple[str, ...]
    helper_section: str
    first_def_line: Optional[int]
    main_guard_start: Optional[int]
    bootstrap_end_line: Optional[int]
    allowed_call_names: Tuple[str, ...]
    definition_time_private_names: Tuple[str, ...]


def _body_nodes(tree: ast.Module) -> List[ast.stmt]:
    return [node for node in tree.body if not is_docstring(node)]


def _first_definition_line(body: List[ast.stmt]) -> Optional[int]:
    return min(
        (
            getattr(node, 'lineno', 0)
            for node in body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ),
        default=None,
    )


def _scaffold_context(
    *,
    schema: dict,
    context: str,
    body: List[ast.stmt],
    allowed_calls: Sequence[str],
) -> Optional[_ScaffoldContext]:
    resolved_context = context_spec(schema, context)
    if resolved_context is None:
        return None
    order = tuple(str(item) for item in resolved_context.get('order', []) if isinstance(item, str))
    if not order:
        return None
    main_guard_start, _main_guard_end = main_guard_span(ast.Module(body=body, type_ignores=[]))
    return _ScaffoldContext(
        order=order,
        helper_section=helper_section_for_context(schema, context) or 'Private Helpers',
        first_def_line=_first_definition_line(body),
        main_guard_start=main_guard_start,
        bootstrap_end_line=_bootstrap_end_line(body, allowed_calls=allowed_calls),
        allowed_call_names=tuple(allowed_calls),
        definition_time_private_names=tuple(
            _definition_time_private_names(ast.Module(body=body, type_ignores=[]))
        ),
    )


def _append_scaffolded_section(
    sections: List[Tuple[str, List[str]]],
    name: str,
    content: List[str],
) -> None:
    if not content:
        return
    if sections and sections[-1][0] == name:
        sections[-1][1].extend(content)
        return
    sections.append((name, list(content)))


def _bootstrap_end_line(body: List[ast.stmt], *, allowed_calls: Sequence[str]) -> Optional[int]:
    first_def_line = _first_definition_line(body)
    lines = [
        int(getattr(node, 'end_lineno', getattr(node, 'lineno', 0)) or 0)
        for node in body
        if (first_def_line is None or int(getattr(node, 'lineno', 0) or 0) < first_def_line)
        if is_bootstrap_statement(node, allowed_calls=allowed_calls)
    ]
    return max(lines) if lines else None
