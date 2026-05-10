"""Validate governed semantic naming rules.

Responsibility: expose semantic naming validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: argument parsing, scope resolution, and reporting only;
naming scan logic lives in runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.runtime.scan import (
    collect_semantic_naming_issues,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.runtime.scan import (
    iter_default_semantic_naming_files,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.runtime.scan import (
    normalize_semantic_naming_path,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.runtime.scan import (
    validate_semantic_naming_exception_inventory,
)
from di_effect_tooling.repo.policy.checks.results import ScopedIssueResult
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Semantic naming'
CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.governance.semantic-naming',
    '[--changed-only]',
    '[--base REF]',
    '[--head REF]',
    '[PATH ...]',
)
CHECK_DESCRIPTION = (
    'Check governed file names, OpenSpec change slugs, and semantic naming exceptions.'
)
_FALLBACK_NOTICE = 'unable to resolve git diff; falling back to full scan'

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_targets(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    paths: Sequence[str],
) -> Tuple[Sequence[str], Optional[str]]:
    if paths:
        return (
            sorted(
                {
                    normalize_semantic_naming_path(path)
                    for path in paths
                    if path and (root / normalize_semantic_naming_path(path)).is_file()
                }
            ),
            None,
        )

    if changed_only:
        base_ref = resolve_diff_base(root, base)
        changed = git_changed_files(root, base_ref, head)
        if changed is None:
            return iter_default_semantic_naming_files(root), _FALLBACK_NOTICE
        return (
            sorted(
                {
                    rel
                    for rel in (normalize_semantic_naming_path(path) for path in changed)
                    if rel and (root / rel).is_file()
                }
            ),
            None,
        )

    return iter_default_semantic_naming_files(root), None


def _collect_check_result(
    root: Path,
    *,
    explicit_paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> ScopedIssueResult:
    issues = validate_semantic_naming_exception_inventory(root)
    targets, notice = _resolve_targets(
        root,
        changed_only=changed_only,
        base=base,
        head=head,
        paths=tuple(explicit_paths or ()),
    )
    issues.extend(collect_semantic_naming_issues(root, targets=targets))
    return ScopedIssueResult(
        scope_paths=tuple(root / target for target in targets),
        issues=tuple(issues),
        scope_notice=notice,
    )


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=_collect_check_result,
    resolve_root=repo_root,
)
main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    run_check=CLI_CHECK.run,
)
