"""Validate package import declarations against package metadata and assembly contracts."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import re
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES,
)
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import iter_package_dirs
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CACHE_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/package_import_contracts.json')

_ALLOWED_INTERNAL_DEPENDENCIES = {
    assembly: set(dependencies)
    for assembly, dependencies in ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES.items()
}
_OPTIONAL_INTERNAL_DEP_PATTERN = re.compile(
    r"""(?:optional|require_optional)\(\s*['"](di-effect-[^'"]+)['"]"""
)
_INTERNAL_IMPORT_TEXT_HINTS = (
    'di_effect_',
    'di-effect-',
    'optional(',
    'require_optional(',
)
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/packaging/requirements.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py'),
)

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path


def _iter_package_dirs(root: Path):  # noqa: ANN202
    """Return package directories through a stable private patch surface."""
    return iter_package_dirs(root)


def _resolve_cache_enabled() -> bool:
    """Return whether package-import cache is enabled."""
    return workflow_resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Return the package-import cache path."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key(package_dirs: Sequence[Path]) -> str:
    """Return a stable cache key for one package-directory set."""
    normalized = sorted(_safe_resolve(path).as_posix() for path in package_dirs)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def _iter_cache_input_paths(root: Path, package_dirs: Sequence[Path]) -> List[Path]:
    """Return cache inputs for one package-import contract scan."""
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
        if not resolved.exists() or resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for package_dir in package_dirs:
        resolved_dir = _safe_resolve(package_dir)
        _add(resolved_dir / 'pyproject.toml')
        src_dir = resolved_dir / 'src'
        if not src_dir.is_dir():
            continue
        for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
            _add(path)

    for rel_path in _CACHE_INPUT_PATHS:
        _add(root / rel_path)

    _add(Path(__file__))
    return sorted(inputs)


def _compute_fingerprint(root: Path, package_dirs: Sequence[Path]) -> Optional[str]:
    """Return a fingerprint for one package-import contract scan."""
    tokens: List[str] = []
    for path in _iter_cache_input_paths(root, package_dirs):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Path,
    cache_entries: dict,
    package_dirs: Sequence[Path],
    fingerprint: str,
) -> None:
    """Persist one successful package-import contract cache entry."""
    cache_entries[_cache_key(package_dirs)] = {'fingerprint': fingerprint}
    save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


def _internal_deps(pyproject: Dict[str, object], project_name: str) -> Set[str]:
    """Collect declared internal package dependencies from project metadata."""
    project = pyproject.get('project')
    if not isinstance(project, dict):
        return set()
    deps = list(project.get('dependencies', []) or [])
    optional = project.get('optional-dependencies', {}) or {}
    for entries in optional.values():
        deps.extend(entries or [])
    internal: Set[str] = set()
    for dep in deps:
        if not isinstance(dep, str):
            continue
        if _is_self_extra(dep, project_name):
            continue
        name = parse_requirement_name(dep)
        if name and name.startswith('di-effect-'):
            internal.add(name)
    return internal


def _is_self_extra(requirement: str, project_name: str) -> bool:
    """Return whether one dependency string refers to the package's own extra."""
    if not project_name:
        return False
    base = requirement.split(';', 1)[0].strip()
    if not base.startswith(f'{project_name}['):
        return False
    return base.endswith(']')


def _module_to_package(module: str) -> Optional[str]:
    """Return internal package name for module, if any."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _collect_imports_from_text(text: str, pattern: re.Pattern) -> Set[str]:
    """Return imported internal package names from one source file."""
    imported = {match.lower() for match in pattern.findall(text)}
    if 'import ' not in text and 'from ' not in text:
        return imported
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return imported
    for target in iter_import_targets(tree):
        package = _module_to_package(target.module)
        if package:
            imported.add(package)
    return imported


def _may_need_internal_import_scan(text: str) -> bool:
    """Return whether source text can contain internal package imports."""
    return any(hint in text for hint in _INTERNAL_IMPORT_TEXT_HINTS)


def _collect_internal_imports(src_dir: Path) -> Set[str]:
    """Collect internal package imports under one package source tree."""
    imported: Set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        if not _may_need_internal_import_scan(text):
            continue
        imported.update(_collect_imports_from_text(text, _OPTIONAL_INTERNAL_DEP_PATTERN))
    return imported


def _package_import_contract_report(
    package_dir: Path,
) -> Tuple[Optional[str], List[str], List[str], List[str], bool]:
    """Return package import contract findings for one package."""
    pyproject = package_dir / 'pyproject.toml'
    src_dir = package_dir / 'src'
    if not pyproject.exists() or not src_dir.exists():
        return None, [], [], [], False
    data = load_pyproject(pyproject)
    project = data.get('project', {})
    package_name = project.get('name')
    if not package_name:
        return None, [], [], [], False
    declared = _internal_deps(data, package_name)
    imported = _collect_internal_imports(src_dir)
    imported.discard(package_name)

    allowed = _ALLOWED_INTERNAL_DEPENDENCIES.get(package_name)
    missing = sorted(dep for dep in imported if dep not in declared)
    unexpected = [] if allowed is None else sorted(dep for dep in imported if dep not in allowed)
    unused = sorted(dep for dep in declared if dep not in imported)
    return package_name, missing, unexpected, unused, allowed is None


def _missing_contract_issues(missing_contracts: List[str]) -> List[str]:
    """Return failure issues for missing assembly dependency contract rows."""
    return [
        'missing assembly dependency contract row: {0}'.format(package_name)
        for package_name in sorted(missing_contracts)
    ]


def _violation_issues(
    violations: List[Tuple[str, List[str], List[str]]],
) -> List[str]:
    """Return flattened failure issues for package import contract violations."""
    issues: List[str] = []
    for package_name, missing, unexpected in violations:
        if missing:
            issues.append('{0}: missing declarations: {1}'.format(package_name, ', '.join(missing)))
        if unexpected:
            issues.append(
                '{0}: imported packages not allowed by assembly dependency contracts: {1}'.format(
                    package_name,
                    ', '.join(unexpected),
                )
            )
    return issues


def _unused_dependency_notice(unused_deps: List[Tuple[str, List[str]]]) -> Optional[str]:
    """Return one compact notice for unused declared internal dependencies."""
    if not unused_deps:
        return None
    items = [
        '{0} -> {1}'.format(package_name, ', '.join(unused)) for package_name, unused in unused_deps
    ]
    return 'unused declared internal dependencies: {0}'.format('; '.join(items))


def _parse_args(argv: Optional[Sequence[str]] = None) -> Tuple[List[str], int]:
    """Parse optional package-scope path arguments."""
    tokens = list(sys.argv[1:] if argv is None else argv)
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Package import contract',
            usage='python -m scripts.checks.check_package_import_contracts [PATH ...]',
            description=(
                'Validate internal package imports for the whole repo or one changed package scope.'
            ),
        )
        return [], 0
    for token in tokens:
        if token.startswith('-'):
            emit_check_error(
                'Package import contract',
                reason='unsupported option: {0}'.format(token),
            )
            return [], 2
    return tokens, 0


def _resolve_requested_package_dir(path: Path, package_dirs: Sequence[Path]) -> Optional[Path]:
    """Return the owning package dir for one requested path."""
    resolved = path.resolve()
    for package_dir in package_dirs:
        try:
            resolved.relative_to(package_dir.resolve())
            return package_dir
        except ValueError:
            continue
    return None


def _resolve_package_dirs(root: Path, requested_paths: Optional[Sequence[str]]) -> List[Path]:
    """Resolve package dirs for full or scoped contract checks."""
    package_dirs = list(_iter_package_dirs(root))
    if not requested_paths:
        return package_dirs
    resolved_dirs: List[Path] = []
    seen: Set[Path] = set()
    for raw in requested_paths:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = root / candidate
        if not candidate.exists():
            continue
        package_dir = _resolve_requested_package_dir(candidate, package_dirs)
        if package_dir is None:
            continue
        package_key = package_dir.resolve()
        if package_key in seen:
            continue
        seen.add(package_key)
        resolved_dirs.append(package_dir)
    return resolved_dirs


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    requested_paths, exit_code = _parse_args(argv)
    if exit_code != 0:
        return exit_code
    root = repo_root()
    package_dirs = _resolve_package_dirs(root, requested_paths)
    cache_path: Optional[Path] = None
    cache_entries = None
    fingerprint: Optional[str] = None
    if _resolve_cache_enabled():
        cache_path = _resolve_cache_path(root)
        cache_entries = load_cache_entries(cache_path, expected_version=CACHE_VERSION)
        fingerprint = _compute_fingerprint(root, package_dirs)
        cached = cache_entries.get(_cache_key(package_dirs), {}) if fingerprint else {}
        if fingerprint and isinstance(cached, dict) and cached.get('fingerprint') == fingerprint:
            emit_check_skip('Package import contract', reason='cache hit')
            return 0
    violations: List[Tuple[str, List[str], List[str]]] = []
    unused_deps: List[Tuple[str, List[str]]] = []
    missing_contracts: List[str] = []

    for package_dir in package_dirs:
        package_name, missing, unexpected, unused, missing_contract = (
            _package_import_contract_report(package_dir)
        )
        if not package_name:
            continue
        if missing_contract:
            missing_contracts.append(package_name)
            continue
        if missing or unexpected:
            violations.append((package_name, missing, unexpected))
        if unused:
            unused_deps.append((package_name, unused))

    if missing_contracts:
        emit_check_failure_report(
            'Package import contract',
            issues=_missing_contract_issues(missing_contracts),
        )
        return 1

    if violations:
        emit_check_failure_report(
            'Package import contract',
            issues=_violation_issues(violations),
        )
        return 1

    notice = _unused_dependency_notice(unused_deps)
    if notice:
        emit_check_notice('Package import contract', notice=notice)
    if cache_path is not None and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, package_dirs, fingerprint)
    emit_check_success('Package import contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
