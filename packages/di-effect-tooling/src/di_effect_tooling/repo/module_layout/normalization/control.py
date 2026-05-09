"""Module-layout normalization control helpers.

Responsibility: load module-layout policy, resolve governed targets, and normalize files or batches.
Usage: import from command surfaces and package-owned normalization tests.
Boundary: normalization control only; CLI reporting and rule enforcement stay in sibling surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.layout.package_boundary import package_boundary_title
from di_effect_tooling.repo.layout.package_boundary import render_package_boundary_text
from di_effect_tooling.repo.module_layout.checker import load_schema as runtime_load_schema
from di_effect_tooling.repo.module_layout.context.calls import context_allowed_top_level_calls
from di_effect_tooling.repo.module_layout.context.promotion import (
    promote_context_for_command_surface,
)
from di_effect_tooling.repo.module_layout.context.promotion import promote_context_for_main_guard
from di_effect_tooling.repo.module_layout.context.promotion import promote_context_for_typer_surface
from di_effect_tooling.repo.module_layout.rules.bootstrap import has_main_guard
from di_effect_tooling.repo.module_layout.rules.bootstrap import main_def_line
from di_effect_tooling.repo.module_layout.rules.execution.entrypoints.typer import has_typer_surface
from di_effect_tooling.repo.module_layout.rules.sections.dividers.requirement import (
    divider_required,
)
from di_effect_tooling.repo.module_layout.rules.sections.parsing import divider_status
from di_effect_tooling.repo.module_layout.topology.subpackages.control import (
    expand_module_layout_subpackage_targets,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    path_allowed_top_level_calls,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_context,
)
from di_effect_tooling.repo.module_layout.topology.targets.context import (
    resolve_module_layout_exports_policy,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    iter_module_layout_target_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    resolve_module_layout_changed_files,
)
from di_effect_tooling.repo.module_layout.topology.targets.selection import (
    resolve_module_layout_explicit_target_files,
)
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

from .scaffold.control import scaffold_sections
from .sections.exports import sync_literal_exports
from .sections.main_sections import split_main_entrypoint_sections
from .sections.ordering import reorder_sections
from .sections.partition import extract_section_partition
from .sections.rendering import render_sections

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SCHEMA_RELATIVE_PATH = Path('rules/lint/module_layout.schema.json')

# ============================================================================
# Public API
# ============================================================================


def default_schema_path(root: Optional[Path] = None) -> Path:
    """Return the canonical module-layout schema path."""
    base = repo_root() if root is None else root
    return base / DEFAULT_SCHEMA_RELATIVE_PATH


def load_module_layout_schema(path: Optional[Path] = None, *, root: Optional[Path] = None) -> dict:
    """Load the canonical module-layout schema payload."""
    schema_path = default_schema_path() if path is None else path
    display_root = root
    if display_root is None:
        display_root = repo_root() if path is None else schema_path.parent
    return runtime_load_schema(schema_path, root=display_root)


def resolve_module_layout_targets(
    root: Path,
    schema: dict,
    *,
    paths: Sequence[Path] = (),
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> List[Path]:
    """Resolve governed module-layout targets for explicit paths or git-changed scope."""
    if paths:
        target_files = resolve_module_layout_explicit_target_files(
            root,
            paths,
            schema,
        )
        if target_files is None:
            raise RuntimeError('Unable to resolve explicit target files.')
        return expand_module_layout_subpackage_targets(
            root,
            target_files,
            schema,
        )
    if not changed_only:
        return iter_module_layout_target_files(root, schema)

    changed = git_changed_files(root, base, head)
    if changed is None:
        raise RuntimeError('Unable to resolve git diff for changed-only run.')
    target_files = resolve_module_layout_changed_files(root, changed, schema)
    return expand_module_layout_subpackage_targets(
        root,
        target_files,
        schema,
    )


def normalize_module_layout_file(
    root: Path,
    path: Path,
    schema: dict,
    context: str,
    apply: bool,
    *,
    rebuild: bool = False,
) -> Tuple[bool, List[str]]:
    """Normalize one governed module-layout file."""
    effective_rebuild = rebuild
    original, lines, tree, context, has_dividers = _load_normalization_inputs(
        path,
        schema,
        context,
        rebuild=effective_rebuild,
    )
    package_boundary_text = _normalized_package_boundary_text(
        path,
        tree,
        context,
    )
    if package_boundary_text is not None:
        if apply:
            write_text_path(path, package_boundary_text, encoding='utf-8')
        return True, []
    partition = _resolve_partition(
        root,
        path,
        lines,
        tree,
        schema,
        context,
        has_dividers=has_dividers,
        rebuild=effective_rebuild,
    )
    if partition is None:
        return False, []
    prefix, sections, suffix = partition

    sections = _hoist_top_level_imports(sections)
    sections = split_main_entrypoint_sections(sections, context)
    sections = sync_literal_exports(
        sections,
        tree,
        context=context,
        exports_policy=resolve_module_layout_exports_policy(
            root,
            path,
            schema,
            context=context,
        ),
    )
    reordered, issues = reorder_sections(sections, context, schema)
    if issues:
        return False, issues
    normalized = (
        '\n'.join(
            render_sections(
                prefix,
                reordered,
                suffix,
                normalize_top_level_spacing=effective_rebuild or not has_dividers,
            )
        )
        + '\n'
    )
    if normalized == original:
        return False, []
    if apply:
        write_text_path(path, normalized, encoding='utf-8')
    return True, []


def normalize_module_layout_targets(
    root: Path,
    targets: Sequence[Path],
    schema: dict,
    *,
    apply: bool,
    rebuild: bool = False,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Normalize one governed target batch and return changed paths plus skipped warnings."""
    changes: List[str] = []
    warnings: Dict[str, List[str]] = {}
    for path in targets:
        context = resolve_module_layout_context(root, path, schema)
        if context == 'other':
            continue
        changed, issues = normalize_module_layout_file(
            root,
            path,
            schema,
            context,
            apply,
            rebuild=rebuild,
        )
        if issues:
            warnings[str(path.relative_to(root))] = issues
            continue
        if changed:
            changes.append(str(path.relative_to(root)))
    return changes, warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _allowed_calls(root: Path, path: Path, schema: dict, context: str) -> Tuple[str, ...]:
    allowed = list(context_allowed_top_level_calls(schema, context))
    for call_name in path_allowed_top_level_calls(root, path, schema):
        if call_name not in allowed:
            allowed.append(call_name)
    return tuple(allowed)


def _hoist_top_level_imports(
    sections: List[Tuple[str, List[str]]],
) -> List[Tuple[str, List[str]]]:
    imports: List[str] = []
    output: List[Tuple[str, List[str]]] = []
    imports_index: Optional[int] = None
    for name, content in sections:
        if name == 'Imports':
            imports_index = len(output)
            output.append((name, list(content)))
            continue
        hoisted, remaining = _extract_top_level_imports(content)
        if hoisted:
            if imports:
                imports.append('')
            imports.extend(hoisted)
        output.append((name, remaining))
    if not imports:
        return output
    if imports_index is None:
        return [('Imports', imports), *output]
    name, content = output[imports_index]
    merged = list(content)
    if merged and merged[-1].strip():
        merged.append('')
    merged.extend(imports)
    output[imports_index] = (name, merged)
    return output


def _extract_top_level_imports(lines: List[str]) -> Tuple[List[str], List[str]]:
    source = '\n'.join(lines) + '\n'
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [], lines
    import_spans = [
        (
            int(getattr(node, 'lineno', 0) or 0) - 1,
            int(getattr(node, 'end_lineno', getattr(node, 'lineno', 0)) or 0),
        )
        for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    if not import_spans:
        return [], lines
    import_line_indexes = set()
    for start, end in import_spans:
        import_line_indexes.update(range(start, end))
    hoisted: List[str] = []
    remaining: List[str] = []
    for index, line in enumerate(lines):
        target = hoisted if index in import_line_indexes else remaining
        target.append(line)
    return hoisted, remaining


def _normalized_package_boundary_text(
    path: Path,
    tree: Optional[ast.Module],
    context: str,
) -> Optional[str]:
    if context != 'package_boundary' or tree is None:
        return None
    if _has_package_boundary_runtime_body(tree):
        return None
    if not _package_boundary_docstring_needs_normalization(path, tree):
        return None
    return render_package_boundary_text(package_boundary_title(path))


def _has_package_boundary_runtime_body(tree: ast.Module) -> bool:
    body = list(tree.body)
    if _package_boundary_docstring_value(tree) is not None:
        body = body[1:]
    return bool(body)


def _package_boundary_docstring_needs_normalization(path: Path, tree: ast.Module) -> bool:
    value = _package_boundary_docstring_value(tree)
    if value is None:
        return True
    return value.strip() != f'{package_boundary_title(path)} package boundary.'


def _package_boundary_docstring_value(tree: ast.Module) -> Optional[str]:
    body = list(tree.body)
    if not body or not isinstance(body[0], ast.Expr):
        return None
    value = body[0].value
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        return value.value
    return None


def _parse_tree(source: str, *, required: bool) -> Optional[ast.Module]:
    if not required:
        return None
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def _load_normalization_inputs(
    path: Path,
    schema: dict,
    context: str,
    *,
    rebuild: bool,
) -> Tuple[str, List[str], Optional[ast.Module], str, bool]:
    original, lines = read_text_lines(path, encoding='utf-8')
    has_dividers = divider_status(lines)
    tree = _parse_tree(
        original,
        required=bool(
            rebuild
            or context == 'library'
            or not has_dividers
            or promote_context_for_main_guard(schema, context)
        ),
    )
    if tree is not None:
        context = _promoted_context(schema, context, tree)
    return original, lines, tree, context, has_dividers


def _resolve_partition(
    root: Path,
    path: Path,
    lines: List[str],
    tree: Optional[ast.Module],
    schema: dict,
    context: str,
    *,
    has_dividers: bool,
    rebuild: bool,
) -> Optional[Tuple[List[str], List[Tuple[str, List[str]]], List[str]]]:
    if rebuild:
        return _scaffold_partition(root, path, lines, tree, schema, context)
    if has_dividers:
        return extract_section_partition(lines)
    if tree is None or not divider_required(tree, lines, context):
        return None
    return _scaffold_partition(root, path, lines, tree, schema, context)


def _scaffold_partition(
    root: Path,
    path: Path,
    lines: List[str],
    tree: Optional[ast.Module],
    schema: dict,
    context: str,
) -> Optional[Tuple[List[str], List[Tuple[str, List[str]]], List[str]]]:
    if tree is None:
        return None
    return scaffold_sections(
        lines,
        tree,
        schema,
        context,
        allowed_calls=_allowed_calls(root, path, schema, context),
    )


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
