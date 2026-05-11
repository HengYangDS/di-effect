"""Enforce the canonical promotion path into integration and release branches.

Responsibility: reject hosted merge/pull requests that bypass the tracked review and promotion branches.
Usage: run via `di-effect repo branch promotion-policy`.
Boundary: reads CI env vars and repository policy; does not modify repository state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.branch_promotion.evaluator import RELEASE_TARGETS_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import BranchPromotionEvaluation
from di_effect_tooling.repo.branch_promotion.evaluator import evaluate_hosted_branch_promotion
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Branch promotion policy'
CHECK_HINT = 'export submit/* into dev first, then promote dev into master'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate the canonical branch promotion path.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the branch promotion validation."""
    return run_local_prepared_command(locals(), runner=_run_promotion_policy_check)


# ============================================================================
# Public API
# ============================================================================


@frozen
class PromotionContext:
    """Resolved merge/pull request context used for validation."""

    provider: str
    source_branch: str
    target_branch: str


# ============================================================================
# Private Helpers
# ============================================================================


def _run_promotion_policy_check(_args: object) -> int:
    return main()


def _resolve_gitlab_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    target_branch = env.get('CI_MERGE_REQUEST_TARGET_BRANCH_NAME', '').strip()
    source_branch = env.get('CI_MERGE_REQUEST_SOURCE_BRANCH_NAME', '').strip()
    if not (target_branch or source_branch):
        return None, ''
    if not target_branch or not source_branch:
        return (
            None,
            'GitLab merge request context is incomplete; expected both '
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME and CI_MERGE_REQUEST_TARGET_BRANCH_NAME.',
        )
    return (
        PromotionContext(
            provider='gitlab',
            source_branch=normalize_branch_name(source_branch),
            target_branch=normalize_branch_name(target_branch),
        ),
        '',
    )


def _resolve_github_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    target_branch = env.get('GITHUB_BASE_REF', '').strip()
    source_branch = env.get('GITHUB_HEAD_REF', '').strip()
    if not (target_branch or source_branch):
        return None, ''
    if not target_branch or not source_branch:
        return (
            None,
            'GitHub pull request context is incomplete; expected both GITHUB_HEAD_REF '
            'and GITHUB_BASE_REF.',
        )
    return (
        PromotionContext(
            provider='github',
            source_branch=normalize_branch_name(source_branch),
            target_branch=normalize_branch_name(target_branch),
        ),
        '',
    )


def _resolve_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    for resolver in (_resolve_gitlab_context, _resolve_github_context):
        context, error = resolver(env)
        if context is not None or error:
            return context, error
    return None, ''


def _evaluate(env: Mapping[str, str]) -> StatusCheckResult:
    context, error = _resolve_context(env)
    if error:
        return StatusCheckResult(
            status='fail',
            rows=(('Release targets', RELEASE_TARGETS_TEXT),),
            issues=(error,),
        )
    if context is None:
        return StatusCheckResult(
            status='skip',
            detail='not running in merge/pull request CI context',
        )
    result: BranchPromotionEvaluation = evaluate_hosted_branch_promotion(
        provider=context.provider,
        source_branch=context.source_branch,
        target_branch=context.target_branch,
    )
    return StatusCheckResult(
        status=result.status,
        detail=result.detail,
        rows=result.rows,
        issues=result.issues,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Evaluate the active hosted merge/pull request context."""
    return run_status_check(CHECK_TITLE, _evaluate, os.environ, hint=CHECK_HINT)
