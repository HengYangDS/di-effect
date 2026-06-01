"""Enforce the canonical promotion path into integration and release branches.

Responsibility: reject hosted merge/pull requests that bypass the tracked review and promotion branches.
Usage: run via `di-effect repo branch promotion-policy`.
Boundary: reads CI env vars and repository policy; does not modify repository state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from typing import Annotated

from attrs import frozen

from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.reporting.output import configure_logging
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.repo.branch_promotion.evaluator import RELEASE_TARGETS_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import BranchPromotionEvaluation
from di_effect_tooling.repo.branch_promotion.evaluator import evaluate_hosted_branch_promotion
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Branch promotion policy'
CHECK_HINT = 'export submit/* into dev first, then promote dev into master'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.branch.promotion-policy')

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate the canonical branch promotion path.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the branch promotion validation."""
    _ = (config_path, config_section)
    configure_logging(log_json)
    return _run_current_environment()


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


def _resolve_gitlab_context(env: Mapping[str, str]) -> tuple[PromotionContext | None, str]:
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


def _resolve_github_context(env: Mapping[str, str]) -> tuple[PromotionContext | None, str]:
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


def _resolve_context(env: Mapping[str, str]) -> tuple[PromotionContext | None, str]:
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


def _run_current_environment() -> int:
    """Evaluate the active hosted merge/pull request context."""
    return run_status_check(CHECK_TITLE, _evaluate, os.environ, hint=CHECK_HINT)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
