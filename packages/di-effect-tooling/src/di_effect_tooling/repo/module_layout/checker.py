"""Module-layout file checker helpers.

Responsibility: load module-layout schema and evaluate one governed file against rule sets.
Usage: import from entrypoint scripts that orchestrate module-layout checks over target files.
Boundary: file-local analysis only; no git diff resolution, cache handling, or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.repo.module_layout.context.promotion import (
    promote_context_for_command_surface,
)
from di_effect_tooling.repo.module_layout.context.promotion import promote_context_for_main_guard
from di_effect_tooling.repo.module_layout.context.promotion import promote_context_for_typer_surface
from di_effect_tooling.repo.module_layout.contract import ModuleLayoutContract
from di_effect_tooling.repo.module_layout.contract import context_contract
from di_effect_tooling.repo.module_layout.rules.bindings import all_assign_line
from di_effect_tooling.repo.module_layout.rules.bootstrap import has_main_guard
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_def_line
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    docstring_format_violations,
)
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import docstring_present
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    docstring_quote_violations,
)
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    function_docstring_violations,
)
from di_effect_tooling.repo.module_layout.rules.documentation.docstrings import (
    private_docstring_reason_violations,
)
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.main import (
    main_section_violations,
)
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.typer import has_typer_surface
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.typer import (
    typer_app_placement_violations,
)
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.typer import (
    typer_command_placement_violations,
)
from di_effect_tooling.repo.module_layout.rules.execution.helper_visibility import (
    script_public_helper_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.requirement import (
    divider_required,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.sections import (
    empty_section_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.sections import (
    section_order_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.sections import (
    section_repeat_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.structure import (
    divider_pair_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.dividers.structure import (
    divider_spacing_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.helper_sections import (
    helper_section_name_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.helper_sections import (
    public_in_helpers_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.parsing import divider_status
from di_effect_tooling.repo.module_layout.rules.sections.parsing import extract_sections
from di_effect_tooling.repo.module_layout.rules.sections.symbol_placement import (
    private_symbol_section_violations,
)
from di_effect_tooling.repo.module_layout.rules.sections.symbol_placement import (
    symbol_section_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    empty_export_shell_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    import_only_shell_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    optional_handle_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    package_boundary_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import public_export_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    pure_forwarding_module_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import trivial_alias_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.definitions import (
    trivial_wrapper_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.imports import (
    dead_bootstrap_binding_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.imports import import_block_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.imports import side_effect_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.name_shape import (
    module_name_shape_violations,
)
from di_effect_tooling.repo.module_layout.rules.surfaces.ordering import module_state_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.ordering import public_private_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.thresholds import module_size_violations
from di_effect_tooling.repo.module_layout.rules.surfaces.thresholds import module_surface_violations
from di_effect_tooling.repo.module_layout.topology.import_owners.collisions import (
    module_package_collision_violations,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_context,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_exports_policy,
)

# ============================================================================
# Public API
# ============================================================================


def load_schema(path: Path, *, root: Optional[Path] = None) -> dict:
    """Load the module-layout schema mapping from disk."""
    display_path = format_path(path, root or path.parent)
    if not path.exists():
        reason = f'schema not found: {display_path}'
        raise FileNotFoundError(reason)
    try:
        raw_text = read_text(path, encoding='utf-8')
    except OSError as exc:
        reason = f'failed to read schema: {display_path} ({exc!s})'
        raise OSError(reason) from exc
    try:
        data = parse_json_mapping(raw_text)
    except ValueError as exc:
        reason = f'invalid schema JSON: {display_path} ({exc!s})'
        raise ValueError(reason) from exc
    except TypeError as exc:
        reason = f'schema must be a JSON object: {display_path}'
        raise TypeError(reason) from exc
    return data


def check_file(
    root: Path,
    path: Path,
    schema: dict,
    *,
    targeted: bool,
) -> Tuple[List[str], List[str]]:
    """Return issues and warnings for one governed file."""
    text, lines = read_text_lines(path, encoding='utf-8')
    has_divider = divider_status(lines)
    context = resolve_module_layout_context(root, path, schema)

    issues: List[str] = []
    warnings: List[str] = []
    issues.extend(module_package_collision_violations(root, path))

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        issues.append(f'Parse error: {exc.msg} (line {exc.lineno})')
        return issues, warnings

    context = _promoted_context(schema, context, tree)
    name_shape_issues, name_shape_warnings = module_name_shape_violations(
        path,
        context,
        schema,
        targeted=targeted,
    )
    issues.extend(name_shape_issues)
    warnings.extend(name_shape_warnings)

    contract = context_contract(schema, context)
    exports_policy = resolve_module_layout_exports_policy(
        root,
        path,
        schema,
        context=context,
    )

    if context != 'package_boundary' and not docstring_present(tree):
        issues.append('Missing module docstring')

    issues.extend(docstring_format_violations(tree, context))
    issues.extend(docstring_quote_violations(lines, tree, context))
    issues.extend(private_docstring_reason_violations(tree, context, schema=schema))
    issues.extend(function_docstring_violations(tree, context, schema))
    issues.extend(
        import_block_violations(
            tree,
            context,
            root=root,
            path=path,
            schema=schema,
        )
    )
    issues.extend(side_effect_violations(tree, context, root=root, path=path, schema=schema))
    issues.extend(dead_bootstrap_binding_violations(tree))
    issues.extend(
        _definition_surface_violations(
            tree,
            context,
            path=path,
            contract=contract,
            targeted=targeted,
            exports_policy=exports_policy,
        )
    )

    if divider_required(tree, lines, context) and not has_divider:
        issues.append('Missing section dividers for module structure')
    if has_divider:
        issues.extend(
            _divider_structure_violations(
                lines,
                tree,
                context,
                schema,
                root=root,
                path=path,
                targeted=targeted,
                exports_policy=exports_policy,
            )
        )

    size_issues, size_warnings = module_size_violations(
        lines,
        context,
        schema,
        targeted=targeted,
    )
    issues.extend(size_issues)
    warnings.extend(size_warnings)
    surface_issues, surface_warnings = module_surface_violations(tree, context, schema)
    issues.extend(surface_issues)
    warnings.extend(surface_warnings)

    return issues, warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _promoted_context(schema: dict, context: str, tree: ast.Module) -> str:
    typer_promoted = promote_context_for_typer_surface(schema, context)
    if typer_promoted and has_typer_surface(tree):
        return typer_promoted
    command_promoted = promote_context_for_command_surface(schema, context)
    if command_promoted and main_def_line(tree) is not None:
        return command_promoted
    main_promoted = promote_context_for_main_guard(schema, context)
    if main_promoted and has_main_guard(tree):
        return main_promoted
    return context


def _definition_surface_violations(
    tree: ast.Module,
    context: str,
    *,
    path: Path,
    contract: Optional[ModuleLayoutContract],
    targeted: bool,
    exports_policy: str,
) -> List[str]:
    _ = exports_policy
    issues: List[str] = []
    issues.extend(empty_export_shell_violations(tree, context))
    issues.extend(import_only_shell_violations(tree, path))
    issues.extend(package_boundary_violations(tree, context))
    issues.extend(public_export_violations(tree, context, targeted=targeted))
    issues.extend(optional_handle_violations(tree, context))
    issues.extend(trivial_alias_violations(tree, context))
    issues.extend(pure_forwarding_module_violations(tree, path, contract))
    issues.extend(trivial_wrapper_violations(tree, context))
    if context == 'library':
        issues.extend(public_private_violations(tree))
        issues.extend(module_state_violations(tree))
    return issues


def _divider_structure_violations(
    lines: List[str],
    tree: ast.Module,
    context: str,
    schema: dict,
    *,
    root: Path,
    path: Path,
    targeted: bool,
    exports_policy: str,
) -> List[str]:
    issues = divider_pair_violations(lines)
    issues.extend(divider_spacing_violations(lines, tree))
    issues.extend(empty_section_violations(lines, tree=tree, context=context))
    issues.extend(helper_section_name_violations(lines, context, schema))
    issues.extend(_export_contract_violations(tree, lines, exports_policy))
    issues.extend(section_order_violations(lines, context, schema))
    issues.extend(section_repeat_violations(lines, context, schema))
    issues.extend(typer_app_placement_violations(tree, lines, context))
    issues.extend(typer_command_placement_violations(tree, lines, context))
    issues.extend(main_section_violations(tree, lines, context))
    issues.extend(script_public_helper_violations(tree, context, path, root))
    issues.extend(
        private_symbol_section_violations(tree, lines, context, schema, targeted=targeted)
    )
    issues.extend(symbol_section_violations(tree, lines, context, schema, targeted=targeted))
    issues.extend(public_in_helpers_violations(tree, lines, context, schema, targeted=targeted))
    return issues


def _export_contract_violations(
    tree: ast.Module,
    lines: List[str],
    exports_policy: str,
) -> List[str]:
    _ = exports_policy
    issues: List[str] = []
    if all_assign_line(tree) is not None:
        issues.append('__all__ export surface is not allowed')
    if any(name == 'Exports' for name, _start, _end in extract_sections(lines)):
        issues.append('Exports section is not allowed')
    return issues
