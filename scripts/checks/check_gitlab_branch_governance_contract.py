#!/usr/bin/env python
"""Validate the tracked GitLab branch governance contract.

Exit codes:
  0: GitLab branch governance contract is valid
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.branch_promotion.policy as branch_promotion_policy
import di_effect_tooling.repo.gitlab_branch_governance_policy as gitlab_branch_governance_policy
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'GitLab branch governance contract'
CONTRIBUTING_DOC_REL = Path('docs/onboarding/contributing.md')
EXPECTED_MERGE_AUTHORITY = 'maintainer'
EXPECTED_SQUASH_POLICY = 'required_or_strongly_preferred'
EXPECTED_DELETE_SOURCE_BRANCH_POLICY = 'preferred'

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path) -> List[str]:
    """Collect GitLab branch-governance contract issues."""
    issues: List[str] = []
    _validate_local_only_contract(issues)
    _validate_review_contract(issues)
    _validate_integration_contract(issues)
    _validate_release_contract(issues)
    _validate_merge_checks(issues)
    _validate_doc_contract(root, issues)
    return issues


def _validate_local_only_contract(issues: List[str]) -> None:
    """Validate local-only execution/proof governance invariants."""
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
    """Validate remote review-surface governance invariants."""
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
        (
            gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_APPROVAL_REQUIRED_INTO_INTEGRATION
        ),
        True,
        issues,
    )


def _validate_integration_contract(issues: List[str]) -> None:
    """Validate integration-branch governance invariants."""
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
        (
            gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_ALLOWED_SOURCE_PREFIXES
        ),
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
    """Validate release-branch governance invariants."""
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
    """Validate edition-agnostic merge checks."""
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
    """Validate the checked contributor-facing Markdown block."""
    doc_path = root / CONTRIBUTING_DOC_REL
    if not doc_path.is_file():
        issues.append(
            'missing contributor doc for GitLab branch governance block: {0}'.format(
                CONTRIBUTING_DOC_REL.as_posix()
            )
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
            'begin={0} end={1}'.format(begin_count, end_count)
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
    """Extract the normalized marked GitLab governance block from document text."""
    marker_begin = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_BEGIN
    marker_end = gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_END
    start = content.find(marker_begin)
    end = content.find(marker_end)
    if start < 0 or end < 0 or end < start:
        return None
    block = content[start + len(marker_begin) : end]
    return block.strip('\r\n')


def _normalize_markdown_block(content: str) -> str:
    """Normalize wrapped Markdown bullets into stable logical lines."""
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
            current = '{0} {1}'.format(current, stripped)
            continue
        current = stripped
    if current:
        normalized_lines.append(current)
    return '\n'.join(normalized_lines)


def _expect_bool(label: str, actual: bool, expected: bool, issues: List[str]) -> None:
    """Report one boolean mismatch."""
    if actual != expected:
        issues.append(
            '{0} must be {1}, got {2}'.format(
                label,
                str(expected).lower(),
                str(actual).lower(),
            )
        )


def _expect_string(label: str, actual: str, expected: str, issues: List[str]) -> None:
    """Report one string mismatch."""
    if actual != expected:
        issues.append('{0} must equal {1!r}, got {2!r}'.format(label, expected, actual))


def _expect_tuple(
    label: str,
    actual: Tuple[str, ...],
    expected: Tuple[str, ...],
    issues: List[str],
) -> None:
    """Report one tuple mismatch."""
    if actual != expected:
        issues.append(
            '{0} must equal {1}, got {2}'.format(
                label,
                _tuple_text(expected),
                _tuple_text(actual),
            )
        )


def _tuple_text(values: Tuple[str, ...]) -> str:
    """Render one tuple for diagnostics."""
    if not values:
        return '<none>'
    return ', '.join(values)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    issues = _collect_issues(repo_root())
    if issues:
        emit_check_failure_report(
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
                'baseline block aligned with task/* -> integration/* -> submit/* -> dev -> '
                'master'
            ),
        )
        return 1

    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
