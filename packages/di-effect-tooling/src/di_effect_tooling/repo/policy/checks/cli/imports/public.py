"""Public import contract CLI.

Responsibility: expose public import contract validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; scan logic lives in package runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

import di_effect_tooling.repo.policy.checks.surfaces.imports.public as public_import_surface
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.result.cache import (
    positional_fingerprint_issue_check_cache,
)
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.imports.public import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.imports.public import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.imports.public import (
    collect_public_import_contract_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.imports.public import (
    compute_public_import_contract_fingerprint,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, paths: Sequence[str]) -> Sequence[str]:
    return collect_public_import_contract_issues(root, paths or None)


def _cache_for_args(argv: Sequence[str]) -> FingerprintIssueCheckCache:
    return positional_fingerprint_issue_check_cache(
        argv,
        public_import_surface,
        fingerprint_provider=compute_public_import_contract_fingerprint,
    )


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues_with_args=_collect_issues,
    hint=CHECK_HINT,
    usage=build_command_plane_tool_text('repo.check.imports.public', '[PATH ...]'),
    description='validate canonical public import paths for policy defaults or scoped files',
    allow_positional_args=True,
    resolve_root=repo_root,
    cache_provider=_cache_for_args,
)

# ============================================================================
# Main
# ============================================================================

main = CLI_CHECK
