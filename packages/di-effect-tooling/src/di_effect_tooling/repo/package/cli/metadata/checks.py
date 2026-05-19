"""Package metadata check command declarations.

Responsibility: expose package metadata access/build/consistency/deployment checks.
Usage: invoked by command-plane package metadata commands.
Boundary: CLI declarations only; package metadata semantics stay in package metadata modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_emit_check_error
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_dispatch_main
from di_effect_tooling.repo.package.metadata.access.audit import (
    collect_package_metadata_access_issues,
)
from di_effect_tooling.repo.package.metadata.build.validation import (
    collect_package_build_target_issues,
)
from di_effect_tooling.repo.package.metadata.consistency.collection import (
    collect_package_metadata_consistency_issues,
)
from di_effect_tooling.repo.package.metadata.deployment.contracts import (
    collect_package_deployment_contract_issues,
)
from di_effect_tooling.repo.package.policy.topology.loading import load_package_topology_policy
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

ACCESS_HINT = (
    'replace direct package metadata access with repo-owned helpers such as '
    'di_effect_tooling.cli.metadata.package, '
    'di_effect_tooling.repo.requirements.groups.dev, '
    'di_effect_tooling.repo.requirements.groups.optional, '
    'di_effect_tooling.repo.policy.checks.quality.testing, or '
    'di_effect_tooling.repo.policy.checks.quality.ruff'
)
DEPLOYMENT_HINT = (
    'keep package build/install/release surfaces aligned on '
    f'"{build_command_plane_tool_text("repo.package.build")}", '
    '"var/artifacts/packages/", and the repo-level '
    f'"{PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}" surface; package roots must not keep '
    'local release logs and package READMEs must link both canonical release docs, '
    f'including the `{PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}` release-doc block'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_build_issues(root: Path) -> Sequence[str]:
    packages = collect_package_records_or_emit_check_error('Package build targets', root=root)
    return [] if packages is None else collect_package_build_target_issues(root, packages)


def _collect_consistency_issues(root: Path) -> Sequence[str]:
    packages = collect_package_records_or_emit_check_error(
        'Package metadata consistency',
        root=root,
    )
    if packages is None:
        return []
    return collect_package_metadata_consistency_issues(packages, load_package_topology_policy())


def _check(
    title: str,
    tool_id: str,
    description: str,
    collector: Callable[[Path], Sequence[str]],
    *,
    hint: str = '',
    error_exit_code: int = 2,
) -> RootIssueCheck:
    return RootIssueCheck(
        title,
        collect_issues=collector,
        resolve_root=repo_root,
        usage=build_command_plane_tool_text(tool_id),
        description=description,
        hint=hint or None,
        error_exit_code=error_exit_code,
    )


# ============================================================================
# Module State
# ============================================================================

ACCESS_CHECK = _check(
    'Package metadata access',
    'repo.package.metadata.access',
    'Reject direct access to restricted package metadata APIs inside governed command surfaces.',
    collect_package_metadata_access_issues,
    hint=ACCESS_HINT,
)
BUILD_CHECK = _check(
    'Package build targets',
    'repo.package.metadata.build',
    'Validate Hatch build targets in package pyproject.toml files.',
    _collect_build_issues,
    error_exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
)
CONSISTENCY_CHECK = _check(
    'Package metadata consistency',
    'repo.package.metadata.consistency',
    'Validate canonical package metadata consistency across tracked packages.',
    _collect_consistency_issues,
    error_exit_code=PACKAGE_METADATA_ERROR_EXIT_CODE,
)
DEPLOYMENT_CHECK = _check(
    'Package deployment contract',
    'repo.package.deployment-contract',
    'Validate canonical package build, install, and release contract surfaces.',
    collect_package_deployment_contract_issues,
    hint=DEPLOYMENT_HINT,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_dispatch_main(
    {
        'repo package deployment-contract': DEPLOYMENT_CHECK,
        'repo package metadata access': ACCESS_CHECK,
        'repo package metadata build': BUILD_CHECK,
        'repo package metadata consistency': CONSISTENCY_CHECK,
    }
)
