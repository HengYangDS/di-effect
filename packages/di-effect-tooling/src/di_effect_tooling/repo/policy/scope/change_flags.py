"""Changed-file scope-flag derivation.

Responsibility: derive policy scope flags from changed paths and CLI-target deltas.
Usage: import from policy scope/runtime modules that need changed-only execution decisions.
Boundary: pure path classification helpers and constants only; no git diff resolution or step execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.metadata.inventory.discovery import is_cli_command_source
from di_effect_tooling.docs.runtime.paths import is_ssot_doc_path
from di_effect_tooling.repo.artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.layout.githooks import GITHOOKS_DIRNAME
from di_effect_tooling.repo.layout.githooks import is_extensionless_githook_entrypoint_path
from di_effect_tooling.repo.layout.packages import CLI_PACKAGE
from di_effect_tooling.repo.layout.packages import COMPAT_PACKAGE
from di_effect_tooling.repo.layout.packages import CORE_PACKAGE
from di_effect_tooling.repo.layout.packages import DATA_PACKAGE
from di_effect_tooling.repo.layout.workspace import DOCS_DIRNAME
from di_effect_tooling.repo.layout.workspace import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout.workspace import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout.workspace import TOOLS_DIRNAME
from di_effect_tooling.repo.policy.model.constants import CLI_TOOLING_PATHS
from di_effect_tooling.repo.policy.model.constants import TEXT_SUFFIXES
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCOPE_PATHS,
)
from di_effect_tooling.repo.policy.scope.surfaces.execution_surface_private import (
    is_execution_surface_private_access_package_entrypoint_path,
)
from di_effect_tooling.repo.policy.scope.surfaces.governance import CONFIG_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.governance import DOC_NAMING_POLICY_SCOPE_TARGETS
from di_effect_tooling.repo.policy.scope.surfaces.governance import (
    GOVERNANCE_REPORTING_SCOPE_TARGETS,
)
from di_effect_tooling.repo.policy.scope.surfaces.governance import HANDOFF_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.governance import HOSTED_CI_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.governance import IDE_CONFIG_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.governance import OPENSPEC_TAXONOMY_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.governance import QUALITY_INVENTORY_EXACT_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.portability import COMPAT_IMPORTS_EXTRA_TARGETS
from di_effect_tooling.repo.policy.scope.surfaces.portability import COMPAT_IMPORTS_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.resource import RESOURCE_SCOPE_PATHS
from di_effect_tooling.repo.policy.scope.surfaces.resource import RESOURCE_URI_SCAN_SUFFIXES
from di_effect_tooling.repo.runtime.surface_registry.catalog import COMMAND_PLANE_SOURCE_PATHS

# ============================================================================
# Types and Constants
# ============================================================================

_OPENSPEC_SPEC_PATH_PARTS = 4
_DOCS_PACKAGE_PREFIX = 'packages/di-effect-tooling/src/di_effect_tooling/docs/'
_QUALITY_INVENTORY_CLI_PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/registry.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/tool/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/dev.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/optional_groups.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/requirements.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/layout/pyproject.py',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_changed(paths: List[str]) -> List[str]:
    return [Path(path).as_posix() for path in paths]


def _has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    return any(path.startswith(prefix) for path in paths for prefix in prefixes)


def _has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    return any(path.endswith(suffix) for path in paths for suffix in suffixes)


def _is_text_path(path: str) -> bool:
    return path.startswith(f'{GITHOOKS_DIRNAME}/') or any(
        path.endswith(suffix) for suffix in TEXT_SUFFIXES
    )


def _is_python_path(path: str) -> bool:
    return path.endswith(('.py', '.pyi')) or is_extensionless_githook_entrypoint_path(path)


def _matches_path_target(path: str, target: str) -> bool:
    return path == target or path.startswith(target + '/')


def _is_compat_import_path(path: str) -> bool:
    if path in COMPAT_IMPORTS_SCOPE_PATHS:
        return True
    if path.startswith(f'{PACKAGES_DIRNAME}/') and path.endswith(('.py', 'pyproject.toml')):
        return True
    if not _is_python_path(path):
        return False
    return any(_matches_path_target(path, target) for target in COMPAT_IMPORTS_EXTRA_TARGETS)


def _is_resource_uri_path(path: str) -> bool:
    if path in RESOURCE_SCOPE_PATHS:
        return True
    return path.lower().endswith(RESOURCE_URI_SCAN_SUFFIXES)


def _is_execution_surface_private_access_path(path: str) -> bool:
    if path in EXECUTION_SURFACE_PRIVATE_ACCESS_SCOPE_PATHS:
        return True
    if path in EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS:
        return True
    if is_execution_surface_private_access_package_entrypoint_path(path):
        return True
    if not path.endswith('.py'):
        return False
    return any(
        _matches_path_target(path, target) for target in EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS
    )


def _is_openspec_taxonomy_path(path: str) -> bool:
    if path in OPENSPEC_TAXONOMY_SCOPE_PATHS:
        return True
    parts = Path(path).parts
    if len(parts) != _OPENSPEC_SPEC_PATH_PARTS or parts[:2] != ('openspec', 'specs'):
        return False
    return parts[3] in {'spec.md', 'capability.toml'}


def _is_governance_reporting_path(path: str) -> bool:
    if any(_matches_path_target(path, target) for target in GOVERNANCE_REPORTING_SCOPE_TARGETS):
        return True
    return path.startswith(
        (
            'docs/architecture/',
            'docs/guides/',
            'docs/adr/',
            'docs/dec/',
            'docs/planning/',
            'docs/_generated/governance_',
        )
    )


def _is_handoff_report_path(path: str) -> bool:
    return path.startswith(SESSION_HANDOFF_REPORTS_ROOT + '/') or (
        path.startswith('var/reports/') and '_session_handoffs/' in path
    )


def _build_change_flags(paths: List[str]) -> Dict[str, bool]:
    normalized = _normalize_changed(paths)
    flags: Dict[str, bool] = {
        'packages': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/']),
        'tools': _has_prefix(normalized, [f'{TOOLS_DIRNAME}/']),
        'tests': _has_prefix(normalized, ['tests/']),
        'specs': _has_prefix(normalized, ['openspec/specs/']),
        'changes': _has_prefix(normalized, ['openspec/changes/']),
        'core': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{CORE_PACKAGE}/']),
        'compat': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{COMPAT_PACKAGE}/']),
        'data': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{DATA_PACKAGE}/']),
        'cli': _has_prefix(
            normalized,
            [
                f'{TOOLS_DIRNAME}/',
                f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/',
            ],
        )
        or any(path in COMMAND_PLANE_SOURCE_PATHS for path in normalized),
        'examples': _has_prefix(normalized, [f'{EXAMPLES_DIRNAME}/']),
        'docs': _has_prefix(normalized, [f'{DOCS_DIRNAME}/', _DOCS_PACKAGE_PREFIX]),
        'docs_md': any(
            path.startswith(f'{DOCS_DIRNAME}/') and path.endswith('.md') for path in normalized
        ),
        'docs_ssot': any(is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME) for path in normalized),
        'planning': _has_prefix(normalized, [f'{DOCS_DIRNAME}/planning/']),
        'idea': _has_prefix(normalized, ['.idea/']) or _has_suffix(normalized, ['.iml']),
        'ide_config': _has_prefix(normalized, ['.config/ide/'])
        or _has_suffix(normalized, ['.iml'])
        or any(path in IDE_CONFIG_SCOPE_PATHS for path in normalized),
        'config': _has_prefix(normalized, ['.config/'])
        or _has_suffix(normalized, ['.pre-commit-config.yaml'])
        or any(path in CONFIG_SCOPE_PATHS for path in normalized),
        'requirements': _has_prefix(normalized, ['requirements'])
        or _has_suffix(normalized, ['.lock']),
        'pyproject': _has_suffix(normalized, ['pyproject.toml']),
        'python': any(_is_python_path(path) for path in normalized),
        'text': any(_is_text_path(path) for path in normalized),
        'markdown': _has_suffix(normalized, ['.md']),
        'resources': _has_prefix(normalized, ['resources/'])
        or any(path in RESOURCE_SCOPE_PATHS for path in normalized),
        'resource_uris': any(_is_resource_uri_path(path) for path in normalized),
        'execution_surface_private_access': any(
            _is_execution_surface_private_access_path(path) for path in normalized
        ),
        'portability_imports': any(_is_compat_import_path(path) for path in normalized),
        'openspec_taxonomy': any(_is_openspec_taxonomy_path(path) for path in normalized),
        'docs_ssot_md': any(
            is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME)
            and path.endswith('.md')
            and not path.startswith(f'{DOCS_DIRNAME}/studies/')
            for path in normalized
        ),
        'docs_ssot_adr': any(
            path.startswith(f'{DOCS_DIRNAME}/adr/') and path.endswith('.md') for path in normalized
        ),
        'docs_ssot_dec': any(
            path.startswith(f'{DOCS_DIRNAME}/dec/') and path.endswith('.md') for path in normalized
        ),
        'toml': _has_suffix(normalized, ['.toml']),
        'lint_config': _has_prefix(normalized, ['.config/lint/']),
        'doc_naming_policy': any(
            any(_matches_path_target(path, target) for target in DOC_NAMING_POLICY_SCOPE_TARGETS)
            for path in normalized
        ),
        'ci_templates': _has_prefix(normalized, ['.config/ci/', '.github/', '.gitlab/'])
        or '.gitlab-ci.yml' in normalized,
        'hosted_ci': _has_prefix(normalized, ['.github/workflows/', '.gitlab/'])
        or '.gitlab-ci.yml' in normalized
        or any(path in HOSTED_CI_SCOPE_PATHS for path in normalized),
        'mcp': _has_prefix(
            normalized,
            [
                '.ai/mcp/',
                'tools/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/',
            ],
        ),
        'handoff': any(_is_handoff_report_path(path) for path in normalized)
        or _has_prefix(
            normalized,
            [
                HANDOFFS_ARTIFACTS_ROOT + '/',
            ],
        )
        or any(path in HANDOFF_SCOPE_PATHS for path in normalized),
        'quality_inventory': any(
            path.startswith(
                (
                    f'{GITHOOKS_DIRNAME}/',
                    '.config/lint/',
                    'docs/_generated/quality_tooling_inventory.',
                    *_QUALITY_INVENTORY_CLI_PATHS,
                )
            )
            or path in COMMAND_PLANE_SOURCE_PATHS
            or path in QUALITY_INVENTORY_EXACT_PATHS
            for path in normalized
        ),
        'governance_reporting': any(_is_governance_reporting_path(path) for path in normalized)
        or '.config/tooling/repo/lint_gates.toml' in normalized
        or '.config/tooling/repo/tool_stack_registry.toml' in normalized
        or '.config/tooling/repo/tool_stack_registry.toml.meta.toml' in normalized,
    }
    flags['policy'] = flags['data']
    return flags


def _is_cli_command_source_path(path: str) -> bool:
    return path in COMMAND_PLANE_SOURCE_PATHS


def _is_cli_command_source_file(path: Path) -> bool:
    return path.exists() and path.is_file()


def _collect_cli_smoke_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    cli_prefix = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/'
    if any(path.startswith(cli_prefix) for path in normalized):
        package_target = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}'
        seen.add(package_target)
        targets.append(package_target)
    for path in normalized:
        if not _is_cli_command_source_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not _is_cli_command_source_file(full_path):
            continue
        if not is_cli_command_source(full_path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _has_missing_cli_surfaces(root: Path, normalized: List[str]) -> bool:
    for path in normalized:
        if not _is_cli_command_source_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.exists():
            return True
    return False


def _resolve_cli_change_flags(root: Path, changed_files: Optional[List[str]]) -> Dict[str, bool]:
    flags: Dict[str, bool] = {
        'cli_apps': False,
        'cli_inventory': False,
        'cli_completions': False,
        'cli_smoke': False,
    }
    if not changed_files:
        return flags
    normalized = _normalize_changed(changed_files)
    cli_tooling_changed = any(path in CLI_TOOLING_PATHS for path in normalized)
    cli_targets = _collect_cli_smoke_targets(root, changed_files)
    missing_cli_surfaces = _has_missing_cli_surfaces(root, normalized)
    cli_apps = bool(cli_targets) or missing_cli_surfaces
    flags['cli_apps'] = cli_apps
    flags['cli_inventory'] = cli_apps or cli_tooling_changed
    flags['cli_completions'] = cli_apps or cli_tooling_changed
    flags['cli_smoke'] = bool(cli_targets)
    return flags
