"""Python AST import-resolution helpers.

Responsibility: collect imported symbol aliases and projected module aliases from AST trees.
Usage: import from AST checks that need reusable import-alias resolution primitives.
Boundary: pure AST analysis only; no filesystem, policy loading, or diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import partial
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def bind_projected_module_alias_resolver(
    *,
    canonical_aliases: Iterable[str] = (),
    import_projections: Optional[Mapping[str, str]] = None,
    from_import_projections: Optional[Mapping[Tuple[str, str], str]] = None,
) -> Callable[[ast.AST], Set[str]]:
    """Return one tree-to-alias resolver with bound module-projection tables."""
    return partial(
        collect_projected_module_aliases,
        canonical_aliases=tuple(canonical_aliases),
        import_projections=dict(import_projections or {}),
        from_import_projections=dict(from_import_projections or {}),
    )


def bind_imported_symbol_alias_map_resolver(
    *,
    module: str,
) -> Callable[..., Dict[str, str]]:
    """Return one imported-symbol alias-map resolver with a bound source module."""
    return partial(
        collect_imported_symbol_alias_map,
        module=module,
    )


def bind_imported_symbol_alias_resolver(
    *,
    module: str,
    symbol: str,
) -> Callable[[ast.AST], Set[str]]:
    """Return one imported-symbol alias-set resolver with a bound module and symbol."""
    return partial(
        collect_imported_symbol_aliases,
        module=module,
        symbol=symbol,
    )


def collect_projected_module_aliases(
    tree: ast.AST,
    *,
    canonical_aliases: Iterable[str] = (),
    import_projections: Optional[Mapping[str, str]] = None,
    from_import_projections: Optional[Mapping[Tuple[str, str], str]] = None,
) -> Set[str]:
    """Return aliases that resolve to projected module paths.

    ``import_projections`` maps an imported module path to the suffix that should be appended to the
    bound local name. ``from_import_projections`` maps ``(module, symbol)`` pairs to the suffix that
    should be appended to the bound local name.
    """
    aliases = set(canonical_aliases)
    import_projection_map = dict(import_projections or {})
    from_import_projection_map = dict(from_import_projections or {})
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                suffix = import_projection_map.get(module_name)
                if suffix is None:
                    continue
                local_name = str(alias.asname or alias.name or '').strip()
                if local_name:
                    aliases.add(f'{local_name}{suffix}')
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            suffix = from_import_projection_map.get((module_name, imported_name))
            if suffix is None:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases.add(f'{local_name}{suffix}')
    return aliases


def collect_imported_symbol_alias_map(
    tree: ast.AST,
    *,
    module: str,
    allowed_symbols: Iterable[str],
) -> Dict[str, str]:
    """Return local alias to imported-symbol mappings for one ``from ... import ...`` source."""
    symbols = set(allowed_symbols)
    aliases: Dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if str(node.module or '').strip() != module:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name not in symbols:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                aliases[local_name] = imported_name
    return aliases


def collect_imported_symbol_aliases(
    tree: ast.AST,
    *,
    module: str,
    symbol: str,
) -> Set[str]:
    """Return local aliases bound from one ``from ... import symbol`` source."""
    return set(
        collect_imported_symbol_alias_map(
            tree,
            module=module,
            allowed_symbols=(symbol,),
        )
    )


def collect_relative_import_modules(tree: ast.AST, *, level: int = 1) -> Tuple[str, ...]:
    """Return unique relative ``from`` import module names in source order."""
    modules: List[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level != level or node.module is None:
            continue
        module_name = str(node.module or '').strip()
        if module_name and module_name not in modules:
            modules.append(module_name)
    return tuple(modules)
