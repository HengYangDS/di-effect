"""Enforce the canonical promotion path into integration and release branches.

Responsibility: Reject hosted merge/pull requests that bypass the tracked review and promotion
branches.
Usage: Run under hosted CI or through the shared run_policy lane.
Boundary: Reads CI env vars and repository policy; does not modify repository state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion_policy import BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion_policy import is_integration_branch
from di_effect_tooling.repo.branch_promotion_policy import is_release_branch
from di_effect_tooling.repo.branch_promotion_policy import is_review_branch
from di_effect_tooling.repo.branch_promotion_policy import normalize_branch_name

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Branch promotion policy'
_ALLOWED_SOURCES_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)
_RELEASE_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_RELEASE_BRANCHES)
_REVIEW_SOURCES_TEXT = '{0}*'.format(BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX)
_INTEGRATION_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)


class PromotionContext(NamedTuple):
    """Resolved merge/pull request context used for validation."""

    provider: str
    source_branch: str
    target_branch: str


class CheckResult(NamedTuple):
    """Structured outcome for one branch-promotion evaluation."""

    status: str
    detail: str = ''
    rows: Tuple[Tuple[str, object], ...] = ()
    issues: Tuple[str, ...] = ()


# ============================================================================
# Helpers
# ============================================================================


def _resolve_gitlab_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    """Resolve GitLab merge-request branch context from env."""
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
    """Resolve GitHub pull-request branch context from env."""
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
    """Resolve the hosted merge/pull request context from env."""
    for resolver in (_resolve_gitlab_context, _resolve_github_context):
        context, error = resolver(env)
        if context is not None or error:
            return context, error
    return None, ''


def _evaluate(env: Mapping[str, str]) -> CheckResult:
    """Evaluate branch-promotion policy against the current CI env."""
    context, error = _resolve_context(env)
    if error:
        return CheckResult(
            status='fail',
            rows=(('Release targets', _RELEASE_TARGETS_TEXT),),
            issues=(error,),
        )
    if context is None:
        return CheckResult(status='skip', detail='not running in merge/pull request CI context')
    if is_integration_branch(context.target_branch):
        if is_review_branch(context.source_branch):
            return CheckResult(
                status='pass',
                detail=(
                    f'{context.provider} context accepted: '
                    f'{context.source_branch} -> {context.target_branch}'
                ),
            )
        return CheckResult(
            status='fail',
            rows=(
                ('Provider', context.provider),
                ('Source branch', context.source_branch),
                ('Target branch', context.target_branch),
                ('Allowed source branches', _REVIEW_SOURCES_TEXT),
            ),
            issues=(
                (
                    f'Integration branch "{context.target_branch}" only accepts review '
                    f'candidate branches: {_REVIEW_SOURCES_TEXT}.'
                ),
                (
                    f'Export the current source branch "{context.source_branch}" into '
                    f'{_REVIEW_SOURCES_TEXT} first, then merge that review branch into '
                    f'{context.target_branch}.'
                ),
            ),
        )
    if not is_release_branch(context.target_branch):
        return CheckResult(
            status='skip',
            detail=(
                f'target branch "{context.target_branch}" is outside managed promotion scope '
                f'({_INTEGRATION_TARGETS_TEXT} -> {_RELEASE_TARGETS_TEXT})'
            ),
        )
    if is_integration_branch(context.source_branch):
        return CheckResult(
            status='pass',
            detail=(
                f'{context.provider} context accepted: '
                f'{context.source_branch} -> {context.target_branch}'
            ),
        )
    return CheckResult(
        status='fail',
        rows=(
            ('Provider', context.provider),
            ('Source branch', context.source_branch),
            ('Target branch', context.target_branch),
            ('Allowed source branches', _ALLOWED_SOURCES_TEXT),
        ),
        issues=(
            (
                f'Release branch "{context.target_branch}" only accepts promotions from '
                f'integration branches: {_ALLOWED_SOURCES_TEXT}.'
            ),
            (
                f'Promote the current source branch "{context.source_branch}" into an integration '
                f'branch first ({_INTEGRATION_TARGETS_TEXT}), then promote that branch into '
                f'{context.target_branch}.'
            ),
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    result = _evaluate(os.environ)
    if result.status == 'skip':
        emit_check_skip(CHECK_TITLE, reason=result.detail)
        return 0
    if result.status == 'pass':
        emit_check_success(CHECK_TITLE, detail=result.detail)
        return 0
    emit_check_failure_report(
        CHECK_TITLE,
        rows=result.rows,
        issues=result.issues,
        hint='export submit/* into dev first, then promote dev into master',
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
