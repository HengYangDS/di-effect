"""Changed-file classification and CLI-scope flag derivation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.inventory import is_cli_script
from di_effect_tooling.docs.paths import is_ssot_doc_path
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.layout import DATA_PACKAGE
from di_effect_tooling.repo.layout import DOCS_DIRNAME
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from di_effect_tooling.repo.policy.constants import CLI_TOOLING_PATHS
from di_effect_tooling.repo.policy.constants import TEXT_SUFFIXES
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_RULES_POLICY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_REGISTRY_PATH
from di_effect_tooling.repo.resource_rules_policy import RESOURCE_URI_SCAN_SUFFIXES
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_POLICY_PATH
from di_effect_tooling.repo.script_private_access_policy import SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS

# ============================================================================
# Helpers
# ============================================================================


def _normalize_changed(paths: List[str]) -> List[str]:
    """Normalize changed file paths to slash-separated form.

    Args:
        paths (List[str]): Raw changed file paths.

    Returns:
        List[str]: Normalized file paths.
    """
    return [Path(path).as_posix() for path in paths]


def _has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    """Return whether any path starts with any prefix.

    Args:
        paths (List[str]): File paths to check.
        prefixes (List[str]): List of path prefixes.

    Returns:
        bool: True if any path matches any prefix.
    """
    return any(path.startswith(prefix) for path in paths for prefix in prefixes)


def _has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    """Return whether any path ends with any suffix.

    Args:
        paths (List[str]): File paths to check.
        suffixes (List[str]): List of path suffixes.

    Returns:
        bool: True if any path matches any suffix.
    """
    return any(path.endswith(suffix) for path in paths for suffix in suffixes)


def _is_text_path(path: str) -> bool:
    """Return True when path belongs to configured text suffixes.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path is a text file.
    """
    return any(path.endswith(suffix) for suffix in TEXT_SUFFIXES)


_COMPAT_IMPORTS_EXTRA_TARGETS = tuple(Path(item).as_posix() for item in PY36_COMPAT_EXTRA_ROOTS)
_COMPAT_IMPORTS_SCOPE_PATHS = {
    COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH,
    PY36_COMPAT_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py',
    'scripts/checks/check_compat_imports.py',
}
_RESOURCE_SCOPE_PATHS = {
    RESOURCE_RULES_POLICY_PATH,
    RESOURCE_URI_REGISTRY_PATH.as_posix(),
    'packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py',
    'scripts/checks/check_resource_schema.py',
    'scripts/checks/check_resource_script_locations.py',
    'scripts/checks/check_resource_uris.py',
    'scripts/generate/generate_resource_registry.py',
}
_RESOURCE_URI_SCAN_SUFFIXES = tuple(str(item).lower() for item in RESOURCE_URI_SCAN_SUFFIXES)
_SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS = tuple(
    Path(item).as_posix() for item in SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS
)
_SCRIPT_PRIVATE_ACCESS_SCOPE_PATHS = {
    SCRIPT_PRIVATE_ACCESS_POLICY_PATH,
    'packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py',
    'scripts/checks/check_script_private_access.py',
}
_OPENSPEC_TAXONOMY_SCOPE_PATHS = {
    '.config/tooling/repo/openspec_dynamic_facets.toml',
    'openspec/specs/README.md',
    'openspec/specs/families.toml',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_capability_profiles.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_dynamic_facets.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/validation.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py',
    'scripts/checks/check_openspec_taxonomy_overview.py',
    'scripts/maintenance/update_openspec_taxonomy_overview.py',
}
_GOVERNANCE_REPORTING_SCOPE_TARGETS = {
    '.config/tooling/repo/config_layout.toml',
    '.config/tooling/repo/governance_reporting.toml',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/registry.py',
    'scripts/checks/check_quality_tooling_inventory.py',
    'scripts/checks/check_section_governance.py',
    'scripts/checks/check_tool_stack_drift.py',
    'scripts/generate/generate_governance_mapping.py',
    'scripts/generate/generate_quality_tool_inventory.py',
    'scripts/maintenance/generate_governance_scorecard.py',
    'scripts/maintenance/generate_governance_weekly_report.py',
}


def _matches_path_target(path: str, target: str) -> bool:
    """Return whether one path belongs to a scoped target.

    Args:
        path (str): File path to check.
        target (str): Target directory or file path.

    Returns:
        bool: True if path matches or is under target.
    """
    return path == target or path.startswith(target + '/')


def _is_compat_import_path(path: str) -> bool:
    """Return whether one path should trigger compat-import policy execution.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path triggers compat-import check.
    """
    if path in _COMPAT_IMPORTS_SCOPE_PATHS:
        return True
    if path.startswith(f'{PACKAGES_DIRNAME}/') and path.endswith(('.py', 'pyproject.toml')):
        return True
    if not path.endswith('.py'):
        return False
    return any(_matches_path_target(path, target) for target in _COMPAT_IMPORTS_EXTRA_TARGETS)


def _is_resource_uri_path(path: str) -> bool:
    """Return whether one path can carry resource URI references.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path is a resource-URI target.
    """
    if path in _RESOURCE_SCOPE_PATHS:
        return True
    return path.lower().endswith(_RESOURCE_URI_SCAN_SUFFIXES)


def _is_script_private_access_path(path: str) -> bool:
    """Return whether one path should trigger script private-access policy execution.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path triggers script-private-access check.
    """
    if path in _SCRIPT_PRIVATE_ACCESS_SCOPE_PATHS:
        return True
    if not path.endswith('.py'):
        return False
    return any(_matches_path_target(path, target) for target in _SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS)


def _is_openspec_taxonomy_path(path: str) -> bool:
    """Return whether one path can affect the published OpenSpec taxonomy overview.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path triggers taxonomy check.
    """
    if path in _OPENSPEC_TAXONOMY_SCOPE_PATHS:
        return True
    parts = Path(path).parts
    if len(parts) != 4 or parts[:2] != ('openspec', 'specs'):
        return False
    return parts[3] in {'spec.md', 'capability.toml'}


def _is_governance_reporting_path(path: str) -> bool:
    """Return whether one path can affect governance reporting artifacts.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path triggers governance check.
    """
    if any(_matches_path_target(path, target) for target in _GOVERNANCE_REPORTING_SCOPE_TARGETS):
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
    """Return True when path belongs to session handoff report roots.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path is a handoff report.
    """
    return path.startswith(SESSION_HANDOFF_REPORTS_ROOT + '/') or (
        path.startswith('var/reports/') and '_session_handoffs/' in path
    )


def _build_change_flags(paths: List[str]) -> Dict[str, bool]:
    """Build policy flags from changed paths.

    Args:
        paths (List[str]): Changed file paths.

    Returns:
        Dict[str, bool]: Governance change flags.
    """
    normalized = _normalize_changed(paths)
    flags: Dict[str, bool] = {
        'packages': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/']),
        'scripts': _has_prefix(normalized, [f'{SCRIPTS_DIRNAME}/']),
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
                f'{SCRIPTS_DIRNAME}/',
                f'{TOOLS_DIRNAME}/',
                f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/',
            ],
        ),
        'examples': _has_prefix(normalized, [f'{EXAMPLES_DIRNAME}/']),
        'docs': _has_prefix(normalized, [f'{DOCS_DIRNAME}/']),
        'docs_md': any(
            path.startswith(f'{DOCS_DIRNAME}/') and path.endswith('.md') for path in normalized
        ),
        'docs_ssot': any(is_ssot_doc_path(path, docs_dirname=DOCS_DIRNAME) for path in normalized),
        'planning': _has_prefix(normalized, [f'{DOCS_DIRNAME}/planning/']),
        'idea': _has_prefix(normalized, ['.idea/']) or _has_suffix(normalized, ['.iml']),
        'ide_config': _has_prefix(normalized, ['.config/ide/'])
        or _has_suffix(normalized, ['.iml'])
        or 'scripts/sync/sync_ide_settings.py' in normalized,
        'config': _has_prefix(normalized, ['.config/'])
        or _has_suffix(normalized, ['.pre-commit-config.yaml'])
        or 'scripts/checks/check_config_layout.py' in normalized,
        'requirements': _has_prefix(normalized, ['requirements'])
        or _has_suffix(normalized, ['.lock']),
        'pyproject': _has_suffix(normalized, ['pyproject.toml']),
        'python': _has_suffix(normalized, ['.py']),
        'text': any(_is_text_path(path) for path in normalized),
        'markdown': _has_suffix(normalized, ['.md']),
        'resources': _has_prefix(normalized, ['resources/'])
        or any(path in _RESOURCE_SCOPE_PATHS for path in normalized),
        'resource_uris': any(_is_resource_uri_path(path) for path in normalized),
        'script_private_access': any(_is_script_private_access_path(path) for path in normalized),
        'compat_imports': any(_is_compat_import_path(path) for path in normalized),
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
        'toml': _has_suffix(normalized, ['.toml']),
        'lint_config': _has_prefix(normalized, ['.config/lint/']),
        'doc_naming_policy': any(
            path
            in {
                '.config/tooling/repo/doc_naming.toml',
                'scripts/checks/check_doc_naming.py',
                'scripts/checks/check_doc_filename_casing.py',
                'scripts/run/doc_checks_plan.py',
                'scripts/run/run_policy.py',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py',
            }
            for path in normalized
        ),
        'ci_templates': _has_prefix(normalized, ['.config/ci/', '.github/', '.gitlab/'])
        or '.gitlab-ci.yml' in normalized,
        'hosted_ci': _has_prefix(normalized, ['.github/workflows/', '.gitlab/'])
        or any(
            path
            in {
                '.gitlab-ci.yml',
                'scripts/maintenance/hosted_ci_validation.py',
                'scripts/maintenance/gitlab_ci_validation.py',
                'scripts/maintenance/external_quality_tools.py',
            }
            for path in normalized
        ),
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
                'scripts/checks/check_handoff_recovery_contract.py',
                'scripts/maintenance/generate_handoff_recovery_contract.py',
            ],
        ),
        'quality_inventory': any(
            path.startswith(
                (
                    'scripts/checks/',
                    'scripts/run/',
                    'scripts/generate/',
                    '.config/lint/',
                    'docs/_generated/quality_tooling_inventory.',
                )
            )
            or path == '.pre-commit-config.yaml'
            or path == 'justfile'
            or path == '.config/tooling/repo/lint_gates.toml'
            or path == '.config/tooling/repo/tool_stack_registry.toml'
            or path == '.config/tooling/repo/tool_stack_registry.toml.meta.toml'
            or path
            == 'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/registry.py'
            or path == 'scripts/checks/check_tool_stack_drift.py'
            for path in normalized
        ),
        'governance_reporting': any(_is_governance_reporting_path(path) for path in normalized)
        or '.config/tooling/repo/lint_gates.toml' in normalized
        or '.config/tooling/repo/tool_stack_registry.toml' in normalized
        or '.config/tooling/repo/tool_stack_registry.toml.meta.toml' in normalized,
    }
    flags['policy'] = flags['data']
    return flags


def _is_cli_script_path(path: str) -> bool:
    """Return True when path points to a scripts/tools Python file.

    Args:
        path (str): File path to check.

    Returns:
        bool: True if path is a CLI script path.
    """
    return path.startswith((f'{SCRIPTS_DIRNAME}/', f'{TOOLS_DIRNAME}/')) and path.endswith('.py')


def _is_cli_script_file(path: Path) -> bool:
    """Return True when path exists and is a file.

    Args:
        path (Path): File path to check.

    Returns:
        bool: True if path is an existing file.
    """
    return path.exists() and path.is_file()


def _collect_cli_smoke_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed CLI targets for smoke/completions checks.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        List[str]: List of CLI smoke targets.
    """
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
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not _is_cli_script_file(full_path):
            continue
        if not is_cli_script(full_path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _has_missing_cli_scripts(root: Path, normalized: List[str]) -> bool:
    """Return whether any CLI script was deleted.

    Args:
        root (Path): Repository root.
        normalized (List[str]): List of normalized changed files.

    Returns:
        bool: True if any CLI script was deleted.
    """
    for path in normalized:
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.exists():
            return True
    return False


def _resolve_cli_change_flags(root: Path, changed_files: Optional[List[str]]) -> Dict[str, bool]:
    """Derive CLI-specific flags for changed-only policy runs.

    Args:
        root (Path): Repository root.
        changed_files (Optional[List[str]]): List of changed files.

    Returns:
        Dict[str, bool]: CLI change flags.
    """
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
    missing_cli_scripts = _has_missing_cli_scripts(root, normalized)
    cli_apps = bool(cli_targets) or missing_cli_scripts
    flags['cli_apps'] = cli_apps
    flags['cli_inventory'] = cli_apps or cli_tooling_changed
    flags['cli_completions'] = cli_apps or cli_tooling_changed
    flags['cli_smoke'] = bool(cli_targets)
    return flags
