"""GitLab branch governance contract check.

Responsibility: validate the tracked GitLab branch governance contract and contributor-facing baseline block.
Usage: run via `di-effect repo branch gitlab-governance`.
Boundary: reads tracked branch-governance policy and contributor docs only; it does not mutate GitLab state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.branch_promotion.policy as branch_promotion_policy
import di_effect_tooling.repo.policy.checks.governance.gitlab.branch as gitlab_branch_governance_policy
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'GitLab branch governance contract'
CONTRIBUTING_DOC_REL = Path('docs/onboarding/contributing.md')
EXPECTED_MERGE_AUTHORITY = 'maintainer'
EXPECTED_SQUASH_POLICY = 'required_or_strongly_preferred'
EXPECTED_DELETE_SOURCE_BRANCH_POLICY = 'preferred'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate the tracked GitLab branch governance contract.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the GitLab branch governance contract check."""
    return run_local_prepared_command(locals(), runner=_run_gitlab_governance_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_gitlab_governance_check(_args: object) -> int:
    return main()


def _collect_issues(root: Path) -> List[str]:
    issues: List[str] = []
    _validate_local_only_contract(issues)
    _validate_review_contract(issues)
    _validate_integration_contract(issues)
    _validate_release_contract(issues)
    _validate_merge_checks(issues)
    _validate_doc_contract(root, issues)
    return issues


def _validate_local_only_contract(issues: List[str]) -> None:
    _expect_tuple(
        'local_only.task_prefixes',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES,
        (branch_promotion_policy.BRANCH_PROMOTION_TASK_BRANCH_PREFIX,),
        issues,
    )
    _expect_tuple(
        'local_only.proof_prefixes',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES,
        (branch_promotion_policy.BRANCH_PROMOTION_PROOF_BRANCH_PREFIX,),
        issues,
    )
    _expect_bool(
        'local_only.remote_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED,
        False,
        issues,
    )
    _expect_bool(
        'local_only.remote_merge_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED,
        False,
        issues,
    )


def _validate_review_contract(issues: List[str]) -> None:
    _expect_tuple(
        'review.prefixes',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES,
        (branch_promotion_policy.BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX,),
        issues,
    )
    _expect_bool(
        'review.developer_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED,
        True,
        issues,
    )
    _expect_bool(
        'review.approval_required_into_integration',
        (gitlab_branch_governance_policy.GITLAB_BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED),
        True,
        issues,
    )


def _validate_integration_contract(issues: List[str]) -> None:
    _expect_tuple(
        'integration.branches',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES,
        branch_promotion_policy.BRANCH_PROMOTION_INTEGRATION_BRANCHES,
        issues,
    )
    expected_canonical = branch_promotion_policy.BRANCH_PROMOTION_INTEGRATION_BRANCHES[0]
    _expect_string(
        'integration.canonical_branch',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH,
        expected_canonical,
        issues,
    )
    _expect_bool(
        'integration.direct_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED,
        False,
        issues,
    )
    _expect_tuple(
        'integration.allowed_source_prefixes',
        (gitlab_branch_governance_policy.GITLAB_BRANCH_INTEGRATION_SOURCE_PREFIXES),
        (branch_promotion_policy.BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX,),
        issues,
    )
    _expect_string(
        'integration.merge_authority',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY,
        EXPECTED_MERGE_AUTHORITY,
        issues,
    )
    _expect_bool(
        'integration.approval_required',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED,
        True,
        issues,
    )


def _validate_release_contract(issues: List[str]) -> None:
    _expect_tuple(
        'release.branches',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES,
        branch_promotion_policy.BRANCH_PROMOTION_RELEASE_BRANCHES,
        issues,
    )
    _expect_bool(
        'release.direct_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED,
        False,
        issues,
    )
    _expect_tuple(
        'release.allowed_source_branches',
        (gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES),
        branch_promotion_policy.BRANCH_PROMOTION_INTEGRATION_BRANCHES,
        issues,
    )
    _expect_string(
        'release.merge_authority',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY,
        EXPECTED_MERGE_AUTHORITY,
        issues,
    )
    _expect_bool(
        'release.approval_required',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED,
        True,
        issues,
    )


def _validate_merge_checks(issues: List[str]) -> None:
    _expect_bool(
        'merge_checks.pipeline_must_pass',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS,
        True,
        issues,
    )
    _expect_bool(
        'merge_checks.discussions_must_be_resolved',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED,
        True,
        issues,
    )
    _expect_string(
        'merge_checks.squash_policy',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY,
        EXPECTED_SQUASH_POLICY,
        issues,
    )
    _expect_string(
        'merge_checks.delete_source_branch_policy',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY,
        EXPECTED_DELETE_SOURCE_BRANCH_POLICY,
        issues,
    )


def _validate_doc_contract(root: Path, issues: List[str]) -> None:
    doc_path = root / CONTRIBUTING_DOC_REL
    if not doc_path.is_file():
        issues.append(
            f'missing contributor doc for GitLab branch governance block: {CONTRIBUTING_DOC_REL.as_posix()}'
        )
        return

    content = read_text(doc_path, encoding='utf-8')
    marker_begin = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_BEGIN
    marker_end = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_END
    begin_count = content.count(marker_begin)
    end_count = content.count(marker_end)
    if begin_count != 1 or end_count != 1:
        issues.append(
            'contributor doc must contain exactly one GitLab governance marker pair: '
            f'begin={begin_count} end={end_count}'
        )
        return

    actual_block = _extract_marked_block(content)
    if actual_block is None:
        issues.append('GitLab governance markers are missing or misordered in contributing.md')
        return

    expected_block = _normalize_markdown_block(
        gitlab_branch_governance_policy.render_gitlab_admin_baseline_markdown()
    )
    if _normalize_markdown_block(actual_block) != expected_block:
        issues.append(
            'docs/onboarding/contributing.md GitLab admin baseline block must match the rendered '
            'policy contract'
        )


def _extract_marked_block(content: str) -> Optional[str]:
    marker_begin = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_BEGIN
    marker_end = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_END
    start = content.find(marker_begin)
    end = content.find(marker_end)
    if start < 0 or end < 0 or end < start:
        return None
    block = content[start + len(marker_begin) : end]
    return block.strip('\r\n')


def _normalize_markdown_block(content: str) -> str:
    normalized_lines = []
    current = ''
    for raw_line in content.strip('\r\n').splitlines():
        stripped = raw_line.strip()
        if not stripped:
            if current:
                normalized_lines.append(current)
                current = ''
            continue
        if stripped.startswith('- '):
            if current:
                normalized_lines.append(current)
            current = stripped
            continue
        if current:
            current = f'{current} {stripped}'
            continue
        current = stripped
    if current:
        normalized_lines.append(current)
    return '\n'.join(normalized_lines)


def _expect_bool(label: str, actual: bool, expected: bool, issues: List[str]) -> None:
    if actual != expected:
        issues.append(f'{label} must be {str(expected).lower()}, got {str(actual).lower()}')


def _expect_string(label: str, actual: str, expected: str, issues: List[str]) -> None:
    if actual != expected:
        issues.append(f'{label} must equal {expected!r}, got {actual!r}')


def _expect_tuple(
    label: str,
    actual: Tuple[str, ...],
    expected: Tuple[str, ...],
    issues: List[str],
) -> None:
    if actual != expected:
        issues.append(f'{label} must equal {_tuple_text(expected)}, got {_tuple_text(actual)}')


def _tuple_text(values: Tuple[str, ...]) -> str:
    if not values:
        return '<none>'
    return ', '.join(values)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Evaluate the tracked GitLab governance contract surfaces."""
    issues = _collect_issues(repo_root())
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[
            (
                'Policy',
                gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_POLICY_PATH,
            ),
            ('Contributing doc', CONTRIBUTING_DOC_REL.as_posix()),
            (
                'Canonical integration branch',
                (
                    gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH
                ),
            ),
            (
                'Review prefixes',
                _tuple_text(
                    gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES
                ),
            ),
        ],
        issues=issues,
        hint=(
            'keep branch promotion policy, GitLab protection rules, and the contributor '
            'baseline block aligned with task/* -> integration/* -> submit/* -> dev -> master'
        ),
    )
