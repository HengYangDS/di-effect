"""Validate typed import boundary contracts and core internal boundary rules."""

# ============================================================================
# Imports
# ============================================================================

import ast
import os
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import IMPORT_BOUNDARY_SCAN_ROOTS
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
)
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.python_ast_scan import iter_top_level_symbol_definitions
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_SCAN_ROOTS = IMPORT_BOUNDARY_SCAN_ROOTS
_EXEMPT_PATH_PREFIXES = IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES
_FORBIDDEN_INTERNAL_PREFIXES = IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES
_FORBIDDEN_CORE_PRIMITIVES = IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
_ORDERED_SOURCE_SCOPE_ROWS = sorted(
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
    key=lambda row: len(row.path_prefix),
    reverse=True,
)
_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX = {
    path_prefix: set(packages)
    for path_prefix, packages in IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX.items()
}

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel_paths(items: Iterable[str]) -> List[str]:
    """Return normalized ordered repo-relative paths."""
    normalized: List[str] = []
    seen = set()
    for raw in items:
        token = str(raw or '').strip().replace('\\', '/').lstrip('./')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _matches_scan_root(rel_path: str) -> bool:
    """Return whether a repo-relative path falls under import-boundary roots."""
    for root in _SCAN_ROOTS:
        prefix = str(root).replace('\\', '/').rstrip('/')
        if not prefix:
            continue
        if rel_path == prefix or rel_path.startswith(prefix + '/'):
            return True
    return False


def _filter_boundary_paths(root: Path, rel_paths: Iterable[str]) -> List[Path]:
    """Return existing Python files within import-boundary scan roots."""
    selected: List[Path] = []
    seen = set()
    for rel in _normalize_rel_paths(rel_paths):
        if not rel.endswith('.py'):
            continue
        if not _matches_scan_root(rel):
            continue
        path = root / rel
        if not path.is_file():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        selected.append(path)
    return selected


def _resolve_manifest_boundary_files(root: Path) -> Optional[List[Path]]:
    """Return changed-scope boundary files when a policy manifest is available."""
    raw = str(os.environ.get(_CHANGED_FILES_MANIFEST_ENV, '') or '').strip()
    if not raw:
        return None
    candidate = Path(raw)
    manifest = candidate if candidate.is_absolute() else (root / candidate)
    if not manifest.is_file():
        return None
    changed = git_changed_files(root, base=None, head=None, include_untracked=False)
    if changed is None:
        return None
    return _filter_boundary_paths(root, changed)


def _can_use_git_file_listing(root: Path) -> bool:
    """Return whether git-relative path listing is safe for the selected root."""
    return (root / '.git').exists()


def _iter_full_boundary_files(root: Path):
    """Iterate full repository files scanned by the import-boundary guard."""
    if _can_use_git_file_listing(root):
        git_paths = git_ls_files(
            root,
            list(_SCAN_ROOTS),
            include_untracked=True,
            suffixes=('.py',),
        )
        if git_paths is not None:
            seen = set()
            for path in git_paths:
                if not path.is_file():
                    continue
                resolved = path.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                yield path
            return
    for rel in _SCAN_ROOTS:
        base = root / rel
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=['.py']):
            yield path


def _iter_boundary_files(root: Path):
    """Iterate repository files scanned by the import-boundary guard."""
    manifest_paths = _resolve_manifest_boundary_files(root)
    if manifest_paths is not None:
        for path in manifest_paths:
            yield path
        return
    for path in _iter_full_boundary_files(root):
        yield path


def _module_to_package(module: str) -> Optional[str]:
    """Return internal package name for module, if any."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _module_internal_prefix(module: str) -> Optional[str]:
    """Return matched forbidden internal module prefix, if any."""
    for prefix in _FORBIDDEN_INTERNAL_PREFIXES:
        if module == prefix or module.startswith(prefix + '.'):
            return prefix
    return None


def _is_exempt_path(path: Path, root: Path) -> bool:
    """Return whether a file path is exempt from core-internal boundary checks."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return any(rel.startswith(prefix) for prefix in _EXEMPT_PATH_PREFIXES)


def _source_scope_for_relpath(rel_path: str):
    """Return the best matching non-package source scope row for a repo-relative path."""
    for row in _ORDERED_SOURCE_SCOPE_ROWS:
        if rel_path.startswith(row.path_prefix):
            return row
    return None


def _collect_boundary_violations(root: Path) -> Tuple[List[str], List[str]]:
    """Collect both core-internal and source-scope import-boundary violations."""
    internal_violations: List[str] = []
    source_scope_violations: List[str] = []
    for path in _iter_boundary_files(root):
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        exempt_path = _is_exempt_path(path, root)
        package_path = rel.startswith('packages/')
        source_scope = None if package_path else _source_scope_for_relpath(rel)
        missing_scope_reported = False
        for target in iter_import_targets(tree):
            if not exempt_path and _module_internal_prefix(target.module) is not None:
                internal_violations.append(
                    '{0}:{1}: forbidden core-internal module import outside exempt boundary: {2}'.format(
                        rel,
                        target.lineno,
                        target.module,
                    )
                )
            if package_path:
                continue
            target_package = _module_to_package(target.module)
            if target_package is None:
                continue
            if source_scope is None:
                if not missing_scope_reported:
                    source_scope_violations.append(
                        '{0}:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'.format(
                            rel
                        )
                    )
                    missing_scope_reported = True
                continue
            allowed_packages = _ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX.get(source_scope.path_prefix)
            if allowed_packages is None:
                source_scope_violations.append(
                    (
                        '{0}:1: allowed target contract is missing for "{1}"; '
                        'update import_boundary_contracts.toml [source_scope]'
                    ).format(
                        rel,
                        source_scope.path_prefix,
                    )
                )
                break
            if target_package in allowed_packages:
                continue
            source_scope_violations.append(
                ('{0}:{1}: import boundary contract violation for "{2}" ({3}): {4} via {5}').format(
                    rel,
                    target.lineno,
                    source_scope.path_prefix,
                    source_scope.source_scope_id,
                    target_package,
                    target.module,
                )
            )
        if exempt_path:
            continue
        for symbol in iter_top_level_symbol_definitions(tree):
            if symbol.name not in _FORBIDDEN_CORE_PRIMITIVES:
                continue
            internal_violations.append(
                '{0}:{1}: {2} "{3}" shadows core primitive; reuse di_effect_core abstraction'.format(
                    rel,
                    symbol.lineno,
                    symbol.kind,
                    symbol.name,
                )
            )
    return internal_violations, source_scope_violations


def _collect_internal_module_boundary_violations(root: Path) -> List[str]:
    """Collect forbidden core-internal imports and primitive shadowing violations."""
    return _collect_boundary_violations(root)[0]


def _collect_source_scope_violations(root: Path) -> List[str]:
    """Collect non-package import-boundary contract violations."""
    return _collect_boundary_violations(root)[1]


def _render_failure_report(
    internal_violations: List[str],
    source_scope_violations: List[str],
) -> str:
    """Render a structured import-boundary failure report."""
    return render_report_payload(
        'Import boundary contracts',
        _failure_report_sections(
            internal_violations=internal_violations,
            source_scope_violations=source_scope_violations,
        ),
    )


def _failure_report_sections(
    *,
    internal_violations: List[str],
    source_scope_violations: List[str],
) -> List[dict]:
    """Return structured import-boundary failure-report sections."""
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Core internal violations', len(internal_violations)),
                ('Source-scope violations', len(source_scope_violations)),
                ('Issues', len(internal_violations) + len(source_scope_violations)),
            ],
        )
    ]
    if internal_violations:
        sections.append(
            section_payload('Core Internal Boundary Violations', bullets=internal_violations)
        )
    if source_scope_violations:
        sections.append(
            section_payload('Source-Scope Contract Violations', bullets=source_scope_violations)
        )
    sections.append(
        section_payload(
            'Hint',
            bullets=[
                'remove forbidden core-internal imports or primitive shadowing outside exempt boundaries',
                'update import_boundary_contracts.toml [source_scope] when allowed package dependencies change',
            ],
        )
    )
    return sections


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    internal_boundary_violations, source_scope_violations = _collect_boundary_violations(root)

    if not internal_boundary_violations and not source_scope_violations:
        emit_check_success('Import boundary contracts')
        return 0

    report_sections = _failure_report_sections(
        internal_violations=internal_boundary_violations,
        source_scope_violations=source_scope_violations,
    )
    emit_report(
        render_report_payload('Import boundary contracts', report_sections),
        level='error',
        report_type='import_boundary_contracts',
        report_title='Import boundary contracts',
        report_sections=report_sections,
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
