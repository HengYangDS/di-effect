"""Module-layout scaffold classification helpers.

Responsibility: map top-level AST nodes onto canonical section names during scaffolding.
Usage: import from scaffold control only.
Boundary: classification only; AST slicing and line rendering stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_cli_assignment,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_cli_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_exception_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_fake_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_fixture_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import _is_main_surface
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_pre_definition_node,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_protocol_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_public_reference_alias,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_test_definition,
)
from di_effect_tooling.repo.module_layout.normalization.scaffold.predicates import (
    _is_type_checking_guard,
)
from di_effect_tooling.repo.module_layout.rules.bootstrap import is_bootstrap_statement
from di_effect_tooling.repo.module_layout.rules.definitions import _direct_binding_records

# ============================================================================
# Types and Constants
# ============================================================================

_PROOF_CONTEXTS = {'test', 'scenario_suite', 'pytest_plugin', 'test_support'}
_DefinitionNode = Union[ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef]

# ============================================================================
# Public API
# ============================================================================


def classify_scaffold_node(
    node: ast.AST,
    *,
    context: str,
    order: Tuple[str, ...],
    helper_section: str,
    first_def_line: Optional[int],
    main_guard_start: Optional[int],
    bootstrap_end_line: Optional[int],
    allowed_calls: Tuple[str, ...],
    definition_time_private_names: Tuple[str, ...] = (),
) -> Optional[str]:
    """Return the target section for one top-level node during divider scaffolding."""
    direct_section = _classify_direct_section(
        node,
        order,
        main_guard_start,
        bootstrap_end_line,
    )
    if direct_section is not None:
        return direct_section

    definition_time_binding = _classify_definition_time_binding(
        node,
        order=order,
        definition_time_private_names=definition_time_private_names,
    )
    if definition_time_binding is not None:
        return definition_time_binding

    pre_definition = _classify_pre_definition_node(
        node,
        context=context,
        order=order,
        first_def_line=first_def_line,
        allowed_calls=allowed_calls,
    )
    if pre_definition is not None:
        return pre_definition

    definition_section = _classify_definition_node(
        node,
        context=context,
        order=order,
        helper_section=helper_section,
        definition_time_private_names=definition_time_private_names,
    )
    if definition_section is not None:
        return definition_section

    return _classify_post_definition_node(node, order, first_def_line)


# ============================================================================
# Private Helpers
# ============================================================================


def _classify_direct_section(
    node: ast.AST,
    order: Tuple[str, ...],
    main_guard_start: Optional[int],
    bootstrap_end_line: Optional[int],
) -> Optional[str]:
    if isinstance(node, (ast.Import, ast.ImportFrom)) and 'Imports' in order:
        if (
            bootstrap_end_line is not None
            and getattr(node, 'lineno', 0) > bootstrap_end_line
            and 'Local Imports' in order
        ):
            return 'Local Imports'
        return 'Imports'
    if _is_type_checking_guard(node) and 'Type Checking' in order:
        return 'Type Checking'
    if _is_cli_assignment(node) and 'CLI' in order:
        return 'CLI'
    if main_guard_start is not None and getattr(node, 'lineno', None) == main_guard_start:
        return 'Entrypoint' if 'Entrypoint' in order else None
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and (
        _is_main_surface(node) and 'Main' in order
    ):
        return 'Main'
    return None


def _classify_definition_time_binding(
    node: ast.AST,
    *,
    order: Tuple[str, ...],
    definition_time_private_names: Tuple[str, ...],
) -> Optional[str]:
    if 'Definition Support' not in order:
        return None
    records = _direct_binding_records(node)
    if records is None:
        return None
    definition_time_names = set(definition_time_private_names)
    if any(name in definition_time_names for name, _lineno in records):
        return 'Definition Support'
    return None


def _classify_pre_definition_node(
    node: ast.AST,
    *,
    context: str,
    order: Tuple[str, ...],
    first_def_line: Optional[int],
    allowed_calls: Tuple[str, ...],
) -> Optional[str]:
    if not _is_pre_definition_node(node, first_def_line):
        return None
    if 'Bootstrap' in order and is_bootstrap_statement(node, allowed_calls=allowed_calls):
        return 'Bootstrap'
    if _is_cli_assignment(node):
        if 'CLI' in order:
            return 'CLI'
        if 'Config' in order:
            return 'Config'
    if context == 'library' and _is_public_reference_alias(node) and 'Public API' in order:
        return 'Public API'
    if context in _PROOF_CONTEXTS and 'Test Data' in order:
        return 'Test Data'
    if 'Types and Constants' in order:
        return 'Types and Constants'
    return 'Config' if 'Config' in order else None


def _classify_definition_node(
    node: ast.AST,
    *,
    context: str,
    order: Tuple[str, ...],
    helper_section: str,
    definition_time_private_names: Tuple[str, ...],
) -> Optional[str]:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return None
    if context in _PROOF_CONTEXTS:
        return _classify_proof_definition(node, order, helper_section)
    if _is_cli_definition(node) and 'CLI' in order:
        return 'CLI'
    if _is_main_surface(node) and 'Main' in order:
        return 'Main'
    if node.name in definition_time_private_names and 'Definition Support' in order:
        return 'Definition Support'
    if getattr(node, 'name', '').startswith('_'):
        return helper_section if helper_section in order else None
    return _classify_public_definition(node, order, helper_section)


def _classify_proof_definition(
    node: _DefinitionNode,
    order: Tuple[str, ...],
    helper_section: str,
) -> str:
    if _is_fixture_definition(node) and 'Fixtures' in order:
        return 'Fixtures'
    if _is_fake_definition(node) and 'Fakes' in order:
        return 'Fakes'
    if _is_test_definition(node) and 'Tests' in order:
        return 'Tests'
    if not node.name.startswith('_') and 'Public API' in order:
        return 'Public API'
    return helper_section if helper_section in order else 'Private Helpers'


def _classify_public_definition(
    node: ast.AST,
    order: Tuple[str, ...],
    helper_section: str,
) -> Optional[str]:
    if _is_exception_definition(node) and 'Exceptions' in order:
        return 'Exceptions'
    if _is_protocol_definition(node) and 'Protocols' in order:
        return 'Protocols'
    if 'Public API' in order:
        return 'Public API'
    return helper_section if helper_section in order else None


def _classify_post_definition_node(
    node: ast.AST,
    order: Tuple[str, ...],
    first_def_line: Optional[int],
) -> Optional[str]:
    if not _is_pre_definition_node(node, first_def_line) and 'Module State' in order:
        return 'Module State'
    if 'Types and Constants' in order:
        return 'Types and Constants'
    return None
