"""Import style CLI.

Responsibility: expose import-style validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; scan logic lives in package runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

import di_effect_tooling.repo.policy.checks.surfaces.imports.style as import_style_surface
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.imports.style import collect_import_style_issues
from di_effect_tooling.repo.policy.checks.surfaces.imports.style import (
    compute_import_style_fingerprint,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def get_check_title() -> str:
    """Return the current import-style check title."""
    return import_style_surface.get_check_title()


def get_check_hint() -> str:
    """Return the current import-style remediation hint."""
    return import_style_surface.get_check_hint()


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, paths: Sequence[str]) -> Sequence[str]:
    return collect_import_style_issues(root, paths or None)


def _positional_args(argv: Sequence[str]) -> Sequence[str]:
    return tuple(token for token in argv if not str(token).startswith('-'))


def _cache_for_args(argv: Sequence[str]) -> FingerprintIssueCheckCache:
    positional_args = tuple(_positional_args(argv))
    return FingerprintIssueCheckCache(
        cache_env=import_style_surface.CACHE_ENV,
        cache_path_env=import_style_surface.CACHE_PATH_ENV,
        default_path=import_style_surface.DEFAULT_CACHE_PATH,
        version=import_style_surface.CACHE_VERSION,
        key=import_style_surface.CACHE_KEY,
        fingerprint_provider=lambda root: compute_import_style_fingerprint(root, positional_args),
    )


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    title_provider=get_check_title,
    collect_issues_with_args=_collect_issues,
    hint_provider=get_check_hint,
    usage=build_command_plane_tool_text('repo.check.imports.style', '[PATH ...]'),
    description='validate canonical module-vs-symbol import forms for policy defaults or scoped files',
    allow_positional_args=True,
    resolve_root=repo_root,
    cache_provider=_cache_for_args,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
