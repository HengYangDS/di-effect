"""Private symbol access boundary check.

Responsibility: fail on cross-package access to private attributes through imported module aliases.
Usage: invoke through ``di-effect repo check boundaries private-symbol-access``.
Boundary: cross-package private symbol access only; import-level privacy stays in private-imports.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.private_symbol_access as private_symbol_cache
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import stable_paths
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.metadata.package import package_module_roots
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import CHANGED_ONLY_PYTHON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_SCAN_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Private symbol access'
CACHE_ENV = private_symbol_cache.CACHE_ENV
CACHE_PATH_ENV = private_symbol_cache.CACHE_PATH_ENV
CACHE_VERSION = private_symbol_cache.CACHE_VERSION
CACHE_KEY = private_symbol_cache.CACHE_KEY
DEFAULT_CACHE_PATH = private_symbol_cache.DEFAULT_CACHE_PATH
_PRIVATE_ATTRIBUTE_TOKEN_RE = re.compile(r'\.\s*_(?!_)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check cross-package private symbol access through imported aliases.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    changed_only: bool = CHANGED_ONLY_PYTHON_OPTION,
    base: Optional[str] = BASE_SCAN_OPTION,
    head: Optional[str] = HEAD_SCAN_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the private symbol access check."""
    return run_local_prepared_command(locals(), runner=_run_private_symbol_access_check)


# ============================================================================
# Public API
# ============================================================================


def compute_private_symbol_access_fingerprint(
    root: Path,
    *,
    package_roots: Optional[Dict[str, Path]] = None,
    targets: Optional[Sequence[Path]] = None,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Optional[str]:
    """Compute the full-scope private-symbol access cache fingerprint."""
    return private_symbol_cache.compute_private_symbol_access_fingerprint(
        root,
        package_roots=package_roots,
        targets=targets,
        changed_only=changed_only,
        base=base,
        head=head,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_private_symbol_access_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    packages = collect_package_records_or_emit_check_error(CHECK_TITLE, root=root)
    if packages is None:
        return PACKAGE_METADATA_ERROR_EXIT_CODE
    package_roots = dict(package_module_roots(packages))
    targets = _resolve_target_files(
        root,
        package_roots,
        changed_only=bool(cli_args.changed_only),
        base=cli_args.base,
        head=cli_args.head,
    )
    if targets is None:
        return 1
    if cli_args.changed_only and not targets:
        emit_check_skip(CHECK_TITLE, reason='no changed package Python files')
        return 0

    def _run_check(_cache_state: object) -> int:
        issues = _collect_private_symbol_access_issues(root, package_roots, targets)
        return emit_issue_check_outcome(
            CHECK_TITLE,
            issues=issues,
            hint=(
                'Expose a public semantic leaf on the owning module instead of reaching '
                'into _private names.'
            ),
        )

    return run_fingerprint_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_private_symbol_access_fingerprint(
            root,
            package_roots=package_roots,
            targets=targets,
            changed_only=bool(cli_args.changed_only),
            base=cli_args.base,
            head=cli_args.head,
        ),
        run_check=_run_check,
    )


def _resolve_target_files(
    root: Path,
    package_roots: Dict[str, Path],
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    if not changed_only:
        return _iter_package_python_files(package_roots)
    try:
        changed = resolve_changed_scope_paths(
            root,
            base=base,
            head=head,
            include_untracked=True,
        )
    except RuntimeError:
        emit_check_notice(
            CHECK_TITLE, notice='unable to resolve git diff; falling back to full scan'
        )
        return _iter_package_python_files(package_roots)
    ownership = _PackageOwnership(package_roots)
    targets = []
    for rel_path in changed:
        if not str(rel_path).endswith('.py'):
            continue
        path = (root / rel_path).resolve()
        if path.is_file() and ownership.owner(path) is not None:
            targets.append(path)
    return stable_paths(targets)


def _iter_package_python_files(package_roots: Dict[str, Path]) -> List[Path]:
    files = []
    for module_path in package_roots.values():
        for path in iter_repo_paths_by_suffix(module_path, suffixes=['.py']):
            if path.is_file():
                files.append(path.resolve())
    return stable_paths(files)


def _collect_private_symbol_access_issues(
    root: Path,
    package_roots: Dict[str, Path],
    targets: Sequence[Path],
) -> List[str]:
    issues = []
    ownership = _PackageOwnership(package_roots)
    for path in targets:
        if not path.is_file():
            continue
        importer = ownership.owner(path)
        if importer is None:
            continue
        try:
            text = read_text(path, encoding='utf-8')
            if _PRIVATE_ATTRIBUTE_TOKEN_RE.search(text) is None:
                continue
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            issues.append(f'{path.relative_to(root).as_posix()}: parse error: {exc}')
            continue
        imported_aliases = _external_import_aliases(tree, importer, package_roots)
        for lineno, owner, attr_name in _private_attribute_accesses(tree, imported_aliases):
            issues.append(
                f'{path.relative_to(root).as_posix()}:{lineno}: private symbol access from {owner}: {attr_name}'
            )
    return issues


def _external_import_aliases(
    tree: ast.Module,
    importer: str,
    package_roots: Dict[str, Path],
) -> Dict[str, str]:
    aliases = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                owner = _module_owner(alias.name, package_roots)
                if owner is None or owner == importer:
                    continue
                local_name = alias.asname or alias.name.split('.', 1)[0]
                aliases[local_name] = owner
        if isinstance(node, ast.ImportFrom) and node.module:
            owner = _module_owner(node.module, package_roots)
            if owner is None or owner == importer:
                continue
            for alias in node.names:
                if alias.name == '*':
                    continue
                aliases[alias.asname or alias.name] = owner
    return aliases


def _private_attribute_accesses(
    tree: ast.Module,
    imported_aliases: Dict[str, str],
) -> List[Tuple[int, str, str]]:
    issues = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute):
            continue
        if not _is_private_name(node.attr):
            continue
        if not isinstance(node.value, ast.Name):
            continue
        owner = imported_aliases.get(node.value.id)
        if owner is None:
            continue
        issues.append((node.lineno, owner, node.attr))
    return issues


def _is_private_name(name: str) -> bool:
    return name.startswith('_') and not name.startswith('__')


def _module_owner(module_name: str, package_roots: Dict[str, Path]) -> Optional[str]:
    head = str(module_name or '').split('.', 1)[0]
    return head if head in package_roots else None


class _PackageOwnership:
    """Fast package-owner lookup for repeated path checks."""

    def __init__(self, package_roots: Dict[str, Path]) -> None:
        """Build a longest-prefix package ownership index."""
        self._roots = tuple(
            sorted(
                (
                    (module_name, module_path.resolve().as_posix().rstrip('/'))
                    for module_name, module_path in package_roots.items()
                ),
                key=lambda item: len(item[1]),
                reverse=True,
            )
        )
        self._owner_by_path: Dict[str, Optional[str]] = {}

    def owner(self, path: Path) -> Optional[str]:
        """Return the package owner for one path."""
        path_text = _path_text(path)
        if path_text in self._owner_by_path:
            return self._owner_by_path[path_text]
        owner = self._resolve_owner(path_text)
        self._owner_by_path[path_text] = owner
        return owner

    def _resolve_owner(self, path_text: str) -> Optional[str]:
        for module_name, module_root in self._roots:
            if path_text == module_root or path_text.startswith(module_root + '/'):
                return module_name
        return None


def _path_text(path: Path) -> str:
    return path.as_posix() if path.is_absolute() else path.resolve().as_posix()


def _owning_package(path: Path, package_roots: Dict[str, Path]) -> Optional[str]:
    return _PackageOwnership(package_roots).owner(path)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
