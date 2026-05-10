"""Githook layout CLI.

Responsibility: expose canonical ``.githooks`` layout validation as one package-owned CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; layout issue collection lives in package policy helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import (
    collect_githook_layout_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.githooks import (
    resolve_changed_githook_layout_targets,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.layout.githooks')
    + ' [--changed-only] [--base REF] [--head REF]'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _run_githook_layout_check(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    targets: Optional[List] = None
    if args.changed_only:
        targets = resolve_changed_githook_layout_targets(
            root,
            base=args.base,
            head=args.head,
        )
        if targets is None:
            emit_check_notice(
                CHECK_TITLE,
                notice='unable to resolve git diff; falling back to full scan',
            )
            targets = None
        elif targets == []:
            emit_check_skip(CHECK_TITLE, reason='no changed .githooks Python layout targets')
            return 0
    issues = collect_githook_layout_issues(root, target_files=targets)
    return emit_issue_check_outcome(CHECK_TITLE, issues=issues, hint=CHECK_HINT)


# ============================================================================
# Module State
# ============================================================================

main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description='Check `.githooks` layout shells and executable-surface boundaries.',
    run_check=_run_githook_layout_check,
    allow_positionals=False,
)
