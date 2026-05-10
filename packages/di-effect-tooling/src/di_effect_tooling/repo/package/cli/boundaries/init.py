"""Check tracked package ``__init__`` boundary rules.

Responsibility: expose package-init boundary validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI parsing and reporting only; repository boundary collection rules live in package
runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.package.boundaries.init.collection import (
    collect_package_init_boundary_issues_from_targets,
)
from di_effect_tooling.repo.package.boundaries.init.collection import (
    resolve_package_init_boundary_targets,
)
from di_effect_tooling.repo.policy.checks.results import ScopedIssueResult
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package init boundary'
_USAGE = (
    'di-effect repo check boundaries package-init '
    '[--changed-only] [--base REF] [--head REF] [PATH ...]'
)
_DESCRIPTION = 'Reject any repo-owned __init__ surface that is not docstring-only.'
_FALLBACK_NOTICE = 'unable to resolve git diff; falling back to full scan'
_HINT = (
    'use concrete module imports; keep repo-owned __init__.py files docstring-only and encode true '
    'exceptions through package_init_boundaries.toml exempt_paths'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_check_result(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> ScopedIssueResult:
    resolution = resolve_package_init_boundary_targets(
        root,
        explicit_paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    targets = tuple(resolution.targets)
    return ScopedIssueResult(
        scope_paths=targets,
        issues=tuple(collect_package_init_boundary_issues_from_targets(root, targets)),
        scope_notice=_FALLBACK_NOTICE if resolution.used_diff_fallback else None,
    )


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=_collect_check_result,
    hint=_HINT,
    resolve_root=repo_root,
)
main = changed_scope_check_main(
    CHECK_TITLE,
    usage=_USAGE,
    description=_DESCRIPTION,
    run_check=CLI_CHECK.run,
)
