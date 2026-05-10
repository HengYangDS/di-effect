"""Governed surface-migration closure issue collection helpers.

Responsibility: fail closed on governed surface migration drift across inventories,
registries, and tracked repo state.
Usage: import from package-owned CLI surfaces or focused contract tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from shutil import which
from typing import FrozenSet
from typing import List
from typing import Tuple

import di_effect_tooling.repo.runtime.surface_registry.catalog as surface_path_registry
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.surface_registry.policy_surfaces import (
    policy_check_surface_paths,
)
from di_effect_tooling.repo.runtime.surface_registry.policy_surfaces import (
    policy_module_surface_paths,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Surface migration closure'
CHECK_HINT = (
    'close governed surface migrations end-to-end: register package-owned policy check CLIs in '
    'surface_paths, keep governance surface roots boundary-only, keep governance surface '
    'registries pointing at tracked files, and remove retired flat, alias, split, or '
    'migration-residue paths from git'
)
_POLICY_CHECK_CLI_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli'
)
_BOUNDARY_ONLY_POLICY_CHECK_CLI_ROOTS = (
    (_POLICY_CHECK_CLI_ROOT, 'policy check CLI root'),
    (_POLICY_CHECK_CLI_ROOT / 'governance', 'governance policy check CLI root'),
)
_GOVERNANCE_SURFACE_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance'
)
_BOUNDARY_ONLY_GOVERNANCE_SURFACE_ROOTS = ((_GOVERNANCE_SURFACE_ROOT, 'governance surface root'),)
_FLAT_SURFACE_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces'
)
_GIT_EXECUTABLE = which('git')
_ALLOWED_FLAT_SURFACE_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/__init__.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/text_boundary.py',
    }
)
_RETIRED_NESTED_SURFACE_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli/config_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli/framework_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/execution/boundary_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/execution/module_entrypoints.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/paths/resolution_wrappers_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/rendering/json_policy.py',
    }
)
_RETIRED_ALIAS_SURFACE_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py',
    }
)
_RETIRED_ROOT_ISSUE_FACADE_STEM = 'root_' + 'issues'
_POLICY_CHECK_CLI_ROOT_TEXT = _POLICY_CHECK_CLI_ROOT.as_posix()
_RETIRED_POLICY_CHECK_FACADE_PATHS = frozenset(
    {
        _POLICY_CHECK_CLI_ROOT_TEXT + '/' + _RETIRED_ROOT_ISSUE_FACADE_STEM + '.py',
    }
)
_RETIRED_POLICY_CHECK_FACADE_PREFIXES = (_POLICY_CHECK_CLI_ROOT / _RETIRED_ROOT_ISSUE_FACADE_STEM,)
_RETIRED_POLICY_CHECK_FACADE_TEXT_ROOTS = (
    Path('packages/di-effect-cli/src'),
    Path('packages/di-effect-tooling/src'),
    Path('.config'),
    Path('.githooks'),
)
_RETIRED_POLICY_CHECK_FACADE_TEXT_SUFFIXES = frozenset(('.json', '.py', '.toml'))
_RETIRED_POLICY_CHECK_FACADE_TEXT_TOKENS = (
    'repo.policy.checks.cli.' + _RETIRED_ROOT_ISSUE_FACADE_STEM,
    'policy/checks/cli/' + _RETIRED_ROOT_ISSUE_FACADE_STEM,
    _RETIRED_ROOT_ISSUE_FACADE_STEM + '.py',
    _RETIRED_ROOT_ISSUE_FACADE_STEM + '/checks',
    'run_root_' + 'issue_check',
    'direct_root_' + 'issue_check_calls',
    'max_direct_root_' + 'issue_check_calls',
    '"callable_attr": "CLI_' + 'CHECK"',
    'CLI_' + 'CHECK(argv',
    'CLI_' + 'CHECK(',
)
_RETIRED_MCP_NORMALIZE_PROFILE_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/normalize/profiles/names.py',
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/normalize/profiles/requirements.py',
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly/normalize/profiles/values.py',
    }
)
_RETIRED_MCP_SCHEMA_FLAT_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/schema.py',
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/schema_normalization.py',
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/schema_requirements.py',
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/schema_validation.py',
    }
)
_RETIRED_SPLIT_MODEL_PATHS = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/authority/_tooling_core/policy/family.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/authority/_tooling_core/policy/lane.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/authority/_tooling_core/policy/model.py',
    }
)
_RETIRED_DIRECTORY_SPLIT_PREFIXES = (
    (
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults'),
        'retired artifact-defaults package residue',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def collect_surface_migration_closure_issues(root: Path) -> List[str]:
    """Collect governed surface-migration closure issues for one repository root."""
    try:
        tracked_paths = _tracked_repo_paths(root)
    except RuntimeError as exc:
        return [str(exc)]
    issues: List[str] = []
    issues.extend(_collect_canonical_surface_tracking_issues(root, tracked_paths))
    issues.extend(_collect_policy_check_cli_root_flatness_issues(root))
    issues.extend(_collect_governance_surface_root_flatness_issues(root))
    issues.extend(_collect_policy_check_cli_inventory_issues(root))
    issues.extend(_collect_governance_registry_tracking_issues(root, tracked_paths))
    issues.extend(_collect_flat_surface_residue_issues(tracked_paths))
    issues.extend(_collect_retired_nested_surface_residue_issues(tracked_paths))
    issues.extend(_collect_retired_alias_surface_residue_issues(root, tracked_paths))
    issues.extend(_collect_retired_policy_check_facade_residue_issues(root, tracked_paths))
    issues.extend(_collect_retired_policy_check_facade_text_residue_issues(root))
    issues.extend(_collect_retired_mcp_schema_flat_residue_issues(root, tracked_paths))
    issues.extend(_collect_retired_mcp_normalize_profile_residue_issues(root, tracked_paths))
    issues.extend(_collect_retired_split_model_residue_issues(root, tracked_paths))
    issues.extend(_collect_retired_directory_split_residue_issues(root, tracked_paths))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_canonical_surface_tracking_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    issues: List[str] = []
    for rel_path in sorted(surface_path_registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS):
        issues.extend(
            _collect_path_tracking_issues(
                root,
                tracked_paths,
                rel_path,
                not_tracked_issue='canonical surface path is not tracked: {0}',
                missing_on_disk_issue='canonical surface path is missing on disk: {0}',
            )
        )
    return issues


def _collect_policy_check_cli_inventory_issues(root: Path) -> List[str]:
    issues: List[str] = []
    tracked_sources = surface_path_registry.TRACKED_CANONICAL_SURFACE_SOURCE_PATHS
    for rel_path in _iter_policy_check_cli_surface_paths(root):
        if rel_path in tracked_sources:
            continue
        issues.append(
            f'package-owned policy check CLI surface is not inventoried in surface_paths: {rel_path}'
        )
    return issues


def _collect_policy_check_cli_root_flatness_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for boundary_root, label in _BOUNDARY_ONLY_POLICY_CHECK_CLI_ROOTS:
        for rel_path in _iter_boundary_root_module_paths(root, boundary_root=boundary_root):
            issues.append(
                f'{label} must stay boundary-only; move direct module into a semantic '
                f'subpackage: {rel_path}'
            )
    return issues


def _collect_governance_surface_root_flatness_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for boundary_root, label in _BOUNDARY_ONLY_GOVERNANCE_SURFACE_ROOTS:
        for rel_path in _iter_boundary_root_module_paths(root, boundary_root=boundary_root):
            issues.append(
                f'{label} must stay boundary-only; move direct module into a semantic '
                f'subpackage: {rel_path}'
            )
    return issues


def _collect_governance_registry_tracking_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    issues: List[str] = []
    for rel_path in policy_check_surface_paths():
        issues.extend(
            _collect_path_tracking_issues(
                root,
                tracked_paths,
                rel_path,
                not_tracked_issue='governance surface registry check path is not tracked: {0}',
                missing_on_disk_issue='governance surface registry check path is missing on disk: {0}',
            )
        )
    for rel_path in policy_module_surface_paths():
        issues.extend(
            _collect_path_tracking_issues(
                root,
                tracked_paths,
                rel_path,
                not_tracked_issue='governance surface registry module path is not tracked: {0}',
                missing_on_disk_issue=(
                    'governance surface registry module path is missing on disk: {0}'
                ),
            )
        )
    return issues


def _collect_flat_surface_residue_issues(tracked_paths: FrozenSet[str]) -> List[str]:
    issues: List[str] = []
    flat_root = _FLAT_SURFACE_ROOT.as_posix()
    for rel_path in sorted(tracked_paths):
        if not rel_path.startswith(flat_root + '/'):
            continue
        if Path(rel_path).parent.as_posix() != flat_root:
            continue
        if not rel_path.endswith('.py') or rel_path in _ALLOWED_FLAT_SURFACE_PATHS:
            continue
        issues.append(
            f'tracked retired flat surface predecessor remains after nested surface migration: {rel_path}'
        )
    return issues


def _collect_retired_nested_surface_residue_issues(tracked_paths: FrozenSet[str]) -> List[str]:
    issues: List[str] = []
    for rel_path in sorted(_RETIRED_NESTED_SURFACE_PATHS & tracked_paths):
        issues.append(
            f'retired nested surface residue remains tracked after private-package convergence: {rel_path}'
        )
    return issues


def _collect_retired_alias_surface_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    return _collect_retired_path_residue_issues(
        root,
        tracked_paths,
        _RETIRED_ALIAS_SURFACE_PATHS,
        residue_label='removed alias-surface residue',
    )


def _collect_retired_policy_check_facade_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    issues = _collect_retired_path_residue_issues(
        root,
        tracked_paths,
        _RETIRED_POLICY_CHECK_FACADE_PATHS,
        residue_label='removed policy-check facade residue',
    )
    for prefix in _RETIRED_POLICY_CHECK_FACADE_PREFIXES:
        residue_paths = _collect_prefix_residue_paths(root, tracked_paths, prefix)
        issues.extend(
            _collect_retired_path_residue_issues(
                root,
                tracked_paths,
                frozenset(residue_paths),
                residue_label='removed policy-check facade residue',
            )
        )
    return issues


def _collect_retired_policy_check_facade_text_residue_issues(root: Path) -> List[str]:
    issues: List[str] = []
    for scan_root in _RETIRED_POLICY_CHECK_FACADE_TEXT_ROOTS:
        base = root / scan_root
        if not base.exists():
            continue
        candidates = [base] if base.is_file() else list(base.rglob('*'))
        for path in candidates:
            if not path.is_file() or path.suffix not in _RETIRED_POLICY_CHECK_FACADE_TEXT_SUFFIXES:
                continue
            try:
                text = read_text(path, encoding='utf-8')
            except (OSError, UnicodeDecodeError):
                continue
            for token in _RETIRED_POLICY_CHECK_FACADE_TEXT_TOKENS:
                if token not in text:
                    continue
                rel_path = path.relative_to(root).as_posix()
                issues.append(
                    'removed policy-check facade text residue remains present: '
                    f'{rel_path} contains {token}'
                )
    return issues


def _collect_retired_mcp_normalize_profile_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    return _collect_retired_path_residue_issues(
        root,
        tracked_paths,
        _RETIRED_MCP_NORMALIZE_PROFILE_PATHS,
        residue_label='retired MCP normalize profile residue',
    )


def _collect_retired_mcp_schema_flat_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    return _collect_retired_path_residue_issues(
        root,
        tracked_paths,
        _RETIRED_MCP_SCHEMA_FLAT_PATHS,
        residue_label='retired MCP schema flat-module residue',
    )


def _collect_retired_split_model_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    return _collect_retired_path_residue_issues(
        root,
        tracked_paths,
        _RETIRED_SPLIT_MODEL_PATHS,
        residue_label='retired split model residue',
    )


def _collect_retired_directory_split_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
) -> List[str]:
    issues: List[str] = []
    for prefix, residue_label in _RETIRED_DIRECTORY_SPLIT_PREFIXES:
        issues.extend(
            _collect_retired_path_residue_issues(
                root,
                tracked_paths,
                frozenset(_collect_prefix_residue_paths(root, tracked_paths, prefix)),
                residue_label=residue_label,
            )
        )
    return issues


def _collect_prefix_residue_paths(
    root: Path,
    tracked_paths: FrozenSet[str],
    prefix: Path,
) -> FrozenSet[str]:
    prefix_path = prefix.as_posix().rstrip('/')
    prefix_token = prefix_path + '/'
    residue_paths = {rel_path for rel_path in tracked_paths if rel_path.startswith(prefix_token)}
    base = root / prefix
    if base.exists() and not base.is_dir():
        residue_paths.add(prefix_path)
    if base.is_dir():
        file_paths = frozenset(
            path.relative_to(root).as_posix() for path in base.rglob('*') if path.is_file()
        )
        if file_paths:
            residue_paths.update(file_paths)
        else:
            residue_paths.add(prefix_path)
    return frozenset(residue_paths)


def _is_retired_policy_check_facade_path(rel_path: str) -> bool:
    normalized = _normalize_path(rel_path)
    if normalized in _RETIRED_POLICY_CHECK_FACADE_PATHS:
        return True
    return any(
        normalized == prefix.as_posix()
        or normalized.startswith(prefix.as_posix().rstrip('/') + '/')
        for prefix in _RETIRED_POLICY_CHECK_FACADE_PREFIXES
    )


def _collect_retired_path_residue_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
    retired_paths: FrozenSet[str],
    *,
    residue_label: str,
) -> List[str]:
    issues: List[str] = []
    for rel_path in sorted(retired_paths):
        tracked = rel_path in tracked_paths
        exists = (root / rel_path).exists()
        if not tracked and not exists:
            continue
        state = 'tracked and present' if tracked and exists else 'tracked' if tracked else 'present'
        issues.append(f'{residue_label} remains {state}: {rel_path}')
    return issues


def _collect_path_tracking_issues(
    root: Path,
    tracked_paths: FrozenSet[str],
    rel_path: str,
    *,
    not_tracked_issue: str,
    missing_on_disk_issue: str,
) -> List[str]:
    normalized = _normalize_path(rel_path)
    if not normalized:
        return []
    issues: List[str] = []
    if normalized not in tracked_paths:
        issues.append(not_tracked_issue.format(normalized))
    if not (root / normalized).is_file():
        issues.append(missing_on_disk_issue.format(normalized))
    return issues


def _iter_policy_check_cli_surface_paths(root: Path) -> Tuple[str, ...]:
    base = root / _POLICY_CHECK_CLI_ROOT
    if not base.is_dir():
        return ()
    return tuple(
        sorted(
            path.relative_to(root).as_posix()
            for path in base.rglob('*.py')
            if path.name != '__init__.py'
            and not _has_private_path_part(path.relative_to(base))
            and not _is_retired_policy_check_facade_path(path.relative_to(root).as_posix())
        )
    )


def _has_private_path_part(path: Path) -> bool:
    return any(part.startswith('_') for part in path.parts)


def _iter_boundary_root_module_paths(
    root: Path,
    *,
    boundary_root: Path,
) -> Tuple[str, ...]:
    base = root / boundary_root
    if not base.is_dir():
        return ()
    return tuple(
        sorted(
            path.relative_to(root).as_posix()
            for path in base.glob('*.py')
            if path.name != '__init__.py'
            and not _is_retired_policy_check_facade_path(path.relative_to(root).as_posix())
        )
    )


def _tracked_repo_paths(root: Path) -> FrozenSet[str]:
    if _GIT_EXECUTABLE is None:
        raise RuntimeError('unable to collect tracked repo paths: `git` executable not found')
    result = run_command(
        [_GIT_EXECUTABLE, 'ls-files', '--cached'],
        cwd=root,
        capture_output=True,
    )
    if command_exit_code(result) == 0:
        return frozenset(
            normalized
            for normalized in (
                _normalize_path(line) for line in command_stdout(result).splitlines()
            )
            if normalized
        )
    stderr = command_stderr(result).strip()
    detail = stderr or f'git ls-files --cached exited with status {command_exit_code(result)}'
    message = f'unable to collect tracked repo paths via `git ls-files --cached`: {detail}'
    raise RuntimeError(message)


def _normalize_path(path: str) -> str:
    return str(path or '').strip().replace('\\', '/')
