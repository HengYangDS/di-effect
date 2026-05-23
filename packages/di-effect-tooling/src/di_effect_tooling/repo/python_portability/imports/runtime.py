"""Portability-import runtime orchestration.

Responsibility: assemble scan targets, cache state, and dependency validation into one portability-import runtime state.
Usage: import from package-owned CLI commands or focused portability-import runtime tests.
Boundary: runtime orchestration and cache mutation only; no CLI output or report rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import cast

from attrs import frozen

import di_effect_tooling.cli.runtime_support.cache as workflow_cache
import di_effect_tooling.repo.policy.contracts.imports.portability as portability_imports_policy
import di_effect_tooling.repo.python_portability.imports.cache_inputs as portability_import_cache_inputs
import di_effect_tooling.repo.python_portability.imports.policy as portability_imports_state
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.python_portability.imports.inspection import collect_scan_violations
from di_effect_tooling.repo.python_portability.imports.inspection import (
    find_disallowed_portability_modules,
)
from di_effect_tooling.repo.python_portability.imports.inspection import package_declares_dependency
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = portability_import_cache_inputs.CACHE_ENV
CACHE_PATH_ENV = portability_import_cache_inputs.CACHE_PATH_ENV
CACHE_VERSION = portability_import_cache_inputs.CACHE_VERSION
DEFAULT_CACHE_PATH = portability_import_cache_inputs.DEFAULT_CACHE_PATH

# ============================================================================
# Public API
# ============================================================================


@frozen
class PortabilityImportCheckResult:
    """Resolved portability-import check state for one repository root."""

    violations: tuple[tuple[Path, int, str], ...]
    disallowed_portability_module_paths: tuple[Path, ...]
    dependency_violations: tuple[Path, ...]
    targets: tuple[Path, ...]
    root: Path = Path()
    cache_hit: bool = False
    cache_path: Path | None = None
    cache_entries: dict | None = None
    fingerprint: str | None = None
    repo_state: dict | None = None


def collect_portability_import_check_result(
    root: Path,
    requested_paths: Sequence[Path] | None,
    *,
    script_path: Path,
) -> PortabilityImportCheckResult:
    """Collect one full portability-import check result, including cache state."""
    defaults = _defaults()
    package_targets = tuple(_resolve_package_targets(root))
    targets = tuple(
        portability_imports_policy.resolve_scan_targets(
            root,
            requested_paths,
            package_roots=[src for src, _package_dir in package_targets],
            extra_paths=defaults.extra_paths,
        )
    )
    cache_path, cache_entries, fingerprint, repo_state, cache_hit = _resolve_cache_context(
        root,
        targets,
        package_targets,
        script_path=script_path,
    )
    if cache_hit:
        return PortabilityImportCheckResult(
            violations=(),
            disallowed_portability_module_paths=(),
            dependency_violations=(),
            targets=targets,
            root=root,
            cache_hit=True,
            cache_path=cache_path,
            cache_entries=cache_entries,
            fingerprint=fingerprint,
            repo_state=repo_state,
        )

    violations, packages_using_typing_extensions = collect_scan_violations(
        root,
        targets,
        package_targets,
    )
    dependency_violations = tuple(
        _collect_dependency_violations(tuple(packages_using_typing_extensions))
    )
    disallowed_portability_module_paths = tuple(find_disallowed_portability_modules(root))
    return PortabilityImportCheckResult(
        violations=tuple(violations),
        disallowed_portability_module_paths=disallowed_portability_module_paths,
        dependency_violations=dependency_violations,
        targets=targets,
        root=root,
        cache_hit=False,
        cache_path=cache_path,
        cache_entries=cache_entries,
        fingerprint=fingerprint,
        repo_state=repo_state,
    )


def persist_portability_import_check_result(result: PortabilityImportCheckResult) -> None:
    """Persist a successful portability-import cache entry when caching is enabled."""
    if result.cache_hit:
        return
    if (
        result.violations
        or result.disallowed_portability_module_paths
        or result.dependency_violations
    ):
        return
    if result.cache_entries is None or result.cache_path is None or not result.fingerprint:
        return
    workflow_cache.save_cache_fingerprint(
        path=result.cache_path,
        entries=result.cache_entries,
        key=portability_imports_policy.cache_key(result.targets, root=result.root),
        fingerprint=result.fingerprint,
        version=CACHE_VERSION,
        extra=None if result.repo_state is None else {'repo_state': result.repo_state},
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_cache_enabled() -> bool:
    return workflow_cache.resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    return workflow_cache.resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _resolve_package_targets(root: Path) -> list[tuple[Path, Path]]:
    return [(src.resolve(), src.parent.resolve()) for src in package_src_paths(root)]


def _resolve_cache_context(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[tuple[Path, Path]],
    *,
    script_path: Path,
) -> tuple[Path | None, dict | None, str | None, dict | None, bool]:
    if not _resolve_cache_enabled():
        return None, None, None, None, False

    cache_path = _resolve_cache_path(root)
    cache_entries = workflow_cache.load_cache_entries(cache_path, expected_version=CACHE_VERSION)
    cached = cache_entries.get(portability_imports_policy.cache_key(targets, root=root), {})
    cached_entry = cast(dict[str, object], cached) if isinstance(cached, dict) else {}
    scope = portability_imports_policy.portability_repo_state_scope(
        root,
        targets,
        package_targets,
        script_path,
    )
    repo_state = portability_imports_policy.compute_portability_repo_state(
        root,
        targets,
        package_targets,
        script_path=script_path,
    )
    if (
        cached_entry
        and repo_state is not None
        and scope.hit(
            root,
            cached_entry.get('repo_state'),
            repo_state,
        )
    ):
        return cache_path, cache_entries, None, repo_state, True

    fingerprint = portability_imports_policy.compute_fingerprint(
        root,
        targets,
        package_targets,
        script_path=script_path,
    )
    if fingerprint and cached_entry.get('fingerprint') == fingerprint:
        if repo_state is not None and not scope.hit(
            root,
            cached_entry.get('repo_state'),
            repo_state,
        ):
            workflow_cache.save_cache_fingerprint(
                path=cache_path,
                entries=cache_entries,
                key=portability_imports_policy.cache_key(targets, root=root),
                fingerprint=fingerprint,
                version=CACHE_VERSION,
                extra={'repo_state': repo_state},
            )
        return cache_path, cache_entries, fingerprint, repo_state, True
    return cache_path, cache_entries, fingerprint, repo_state, False


def _collect_dependency_violations(
    packages_using_typing_extensions: Sequence[Path],
) -> list[Path]:
    defaults = _defaults()
    dependency_violations: list[Path] = []
    if not defaults.required_typing_extensions_dependency:
        return dependency_violations
    for package_dir in sorted(packages_using_typing_extensions):
        if package_declares_dependency(package_dir, defaults.required_typing_extensions_dependency):
            continue
        dependency_violations.append(package_dir / 'pyproject.toml')
    return dependency_violations


def _defaults() -> RuntimeNamespace:
    defaults = portability_imports_state.DEFAULTS
    if defaults is None:
        raise RuntimeError('Portability import defaults failed to load.')
    return defaults
