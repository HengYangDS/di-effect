"""Validate agent harness review-trigger applicability for changed paths.

Responsibility: expose agent-harness trigger applicability validation as a changed-scope CLI.
Usage: invoke via ``di-effect repo check governance agent-harness-trigger-applicability``.
Boundary: CLI option binding and report emission only; inspection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.trigger_applicability import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.trigger_applicability import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.trigger_applicability import (
    collect_agent_harness_trigger_applicability_issues,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.governance.agent-harness-trigger-applicability',
    '[--changed-only]',
    '[--base REF]',
    '[--head REF]',
    '[PATH ...]',
)
CHECK_DESCRIPTION = (
    'Check that changed agent-harness surfaces carry review trigger handling evidence.'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    changed_paths = _resolve_changed_paths(root, args)
    if changed_paths is None:
        emit_check_error(CHECK_TITLE, reason='unable to resolve changed-scope paths')
        return 2
    issues = collect_agent_harness_trigger_applicability_issues(root, changed_paths)
    return emit_issue_check_outcome(
        CHECK_TITLE,
        issues=issues,
        hint=CHECK_HINT,
        success_detail=f'changed scope: {len(changed_paths)} file(s)',
    )


def _resolve_changed_paths(root: Path, args: ChangedScopeCliArgs) -> tuple[str, ...] | None:
    if args.paths:
        return tuple(args.paths)
    if not args.changed_only:
        return ()
    try:
        return resolve_changed_scope_paths(
            root,
            base=args.base,
            head=args.head,
            include_untracked=True,
        )
    except RuntimeError:
        return None


# ============================================================================
# Module State
# ============================================================================

main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    run_check=_run,
)
