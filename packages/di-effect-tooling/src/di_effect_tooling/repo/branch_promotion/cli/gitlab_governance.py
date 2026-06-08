"""GitLab branch governance contract check.

Responsibility: validate the tracked GitLab branch governance contract and contributor-facing baseline block.
Usage: run via `di-effect repo branch gitlab-governance`.
Boundary: reads tracked branch-governance policy and contributor docs only; it does not mutate GitLab state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.branch_promotion.policy as branch_promotion_policy
import di_effect_tooling.repo.policy.checks.governance.gitlab.branch as gitlab_branch_governance_policy
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'GitLab branch governance contract'
CONTRIBUTING_DOC_REL = Path('CONTRIBUTING.md')
EXPECTED_MERGE_AUTHORITY = 'maintainer'
EXPECTED_SQUASH_POLICY = 'required_or_strongly_preferred'
EXPECTED_DELETE_SOURCE_BRANCH_POLICY = 'preferred'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.branch.gitlab-governance')
_EXPLICIT_OPTIONS = {
    'project_json': ('--project-json',),
    'protected_branches_json': ('--protected-branches-json',),
    'commit_signature_json': ('--commit-signature-json',),
    'require_remote_observation': ('--require-remote-observation',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate the tracked GitLab branch governance contract.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    project_json: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--project-json',
            help='Retained GitLab project API JSON payload, captured with license=true.',
            show_default=False,
        ),
    ] = None,
    protected_branches_json: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--protected-branches-json',
            help='Retained GitLab protected branches API JSON payload.',
            show_default=False,
        ),
    ] = None,
    commit_signature_json: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--commit-signature-json',
            help='Retained GitLab commit signature API JSON payload.',
            show_default=False,
        ),
    ] = None,
    require_remote_observation: Annotated[
        bool,
        cyclopts.Parameter(
            name='--require-remote-observation',
            negative=False,
            help='Fail when any GitLab remote-observation payload is omitted.',
            show_default=False,
        ),
    ] = False,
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
            help='TOML table path for config defaults.',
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
    """Run the GitLab branch governance contract check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_gitlab_governance_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_gitlab_governance_check(args: object) -> int:
    return _evaluate_gitlab_governance_check(
        project_json=_optional_attr(args, 'project_json'),
        protected_branches_json=_optional_attr(args, 'protected_branches_json'),
        commit_signature_json=_optional_attr(args, 'commit_signature_json'),
        require_remote_observation=bool(getattr(args, 'require_remote_observation', False)),
    )


def _collect_issues(
    root: Path,
    *,
    project_json: str | None = None,
    protected_branches_json: str | None = None,
    commit_signature_json: str | None = None,
    require_remote_observation: bool = False,
) -> list[str]:
    issues: list[str] = []
    _validate_local_only_contract(issues)
    _validate_review_contract(issues)
    _validate_integration_contract(issues)
    _validate_release_contract(issues)
    _validate_merge_checks(issues)
    _validate_doc_contract(root, issues)
    _validate_remote_observation_contract(
        root,
        issues,
        project_json=project_json,
        protected_branches_json=protected_branches_json,
        commit_signature_json=commit_signature_json,
        require_remote_observation=require_remote_observation,
    )
    return issues


def _validate_local_only_contract(issues: list[str]) -> None:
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
        expected=False,
        issues=issues,
    )
    _expect_bool(
        'local_only.remote_merge_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED,
        expected=False,
        issues=issues,
    )


def _validate_review_contract(issues: list[str]) -> None:
    _expect_tuple(
        'review.prefixes',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES,
        (branch_promotion_policy.BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX,),
        issues,
    )
    _expect_bool(
        'review.developer_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED,
        expected=True,
        issues=issues,
    )
    _expect_bool(
        'review.approval_required_into_integration',
        (gitlab_branch_governance_policy.GITLAB_BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED),
        expected=True,
        issues=issues,
    )


def _validate_integration_contract(issues: list[str]) -> None:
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
        expected=False,
        issues=issues,
    )
    _expect_bool(
        'integration.maintainer_closeout_push_allowed',
        (
            gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED
        ),
        expected=True,
        issues=issues,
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
        expected=True,
        issues=issues,
    )


def _validate_release_contract(issues: list[str]) -> None:
    _expect_tuple(
        'release.branches',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES,
        branch_promotion_policy.BRANCH_PROMOTION_RELEASE_BRANCHES,
        issues,
    )
    _expect_bool(
        'release.direct_push_allowed',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED,
        expected=False,
        issues=issues,
    )
    _expect_bool(
        'release.maintainer_closeout_push_allowed',
        (
            gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED
        ),
        expected=True,
        issues=issues,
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
        expected=True,
        issues=issues,
    )


def _validate_merge_checks(issues: list[str]) -> None:
    _expect_bool(
        'merge_checks.pipeline_must_pass',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS,
        expected=True,
        issues=issues,
    )
    _expect_bool(
        'merge_checks.discussions_must_be_resolved',
        gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED,
        expected=True,
        issues=issues,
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


def _validate_doc_contract(root: Path, issues: list[str]) -> None:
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
        issues.append('GitLab governance markers are missing or misordered in CONTRIBUTING.md')
        return

    expected_block = _normalize_markdown_block(
        gitlab_branch_governance_policy.render_gitlab_admin_baseline_markdown()
    )
    if _normalize_markdown_block(actual_block) != expected_block:
        issues.append(
            'CONTRIBUTING.md GitLab admin baseline block must match the rendered policy contract'
        )


def _validate_remote_observation_contract(
    root: Path,
    issues: list[str],
    *,
    project_json: str | None,
    protected_branches_json: str | None,
    commit_signature_json: str | None,
    require_remote_observation: bool,
) -> None:
    project_payload = _read_observation_payload(root, project_json, 'project_metadata', issues)
    branches_payload = _read_observation_payload(
        root,
        protected_branches_json,
        'branch_protection',
        issues,
    )
    signature_payload = _read_observation_payload(
        root,
        commit_signature_json,
        'commit_signature',
        issues,
    )
    issues.extend(
        gitlab_branch_governance_policy.validate_gitlab_remote_observation(
            project_payload=project_payload,
            protected_branches_payload=branches_payload,
            commit_signature_payload=signature_payload,
            require_observation=require_remote_observation,
        )
    )


def _read_observation_payload(
    root: Path,
    path_value: str | None,
    label: str,
    issues: list[str],
) -> object | None:
    if path_value is None:
        return None
    path = Path(path_value)
    resolved = path if path.is_absolute() else root / path
    if not resolved.is_file():
        issues.append(f'{label} observation payload is missing: {path_value}')
        return None
    try:
        return gitlab_branch_governance_policy.read_gitlab_observation_payload(resolved)
    except (OSError, TypeError, ValueError) as exc:
        issues.append(f'{label} observation payload could not be read: {exc}')
        return None


def _optional_attr(args: object, name: str) -> str | None:
    value = getattr(args, name, None)
    return value if isinstance(value, str) and value else None


def _extract_marked_block(content: str) -> str | None:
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


def _expect_bool(label: str, actual: bool, expected: bool, issues: list[str]) -> None:
    if actual != expected:
        issues.append(f'{label} must be {str(expected).lower()}, got {str(actual).lower()}')


def _expect_string(label: str, actual: str, expected: str, issues: list[str]) -> None:
    if actual != expected:
        issues.append(f'{label} must equal {expected!r}, got {actual!r}')


def _expect_tuple(
    label: str,
    actual: tuple[str, ...],
    expected: tuple[str, ...],
    issues: list[str],
) -> None:
    if actual != expected:
        issues.append(f'{label} must equal {_tuple_text(expected)}, got {_tuple_text(actual)}')


def _tuple_text(values: tuple[str, ...]) -> str:
    if not values:
        return '<none>'
    return ', '.join(values)


def _evaluate_gitlab_governance_check(
    *,
    project_json: str | None = None,
    protected_branches_json: str | None = None,
    commit_signature_json: str | None = None,
    require_remote_observation: bool = False,
) -> int:
    """Evaluate the tracked GitLab governance contract surfaces."""
    issues = _collect_issues(
        repo_root(),
        project_json=project_json,
        protected_branches_json=protected_branches_json,
        commit_signature_json=commit_signature_json,
        require_remote_observation=require_remote_observation,
    )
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
            (
                'Remote observation',
                'optional GitLab API payloads; use --require-remote-observation for closeout',
            ),
        ],
        issues=issues,
        hint=(
            'keep branch promotion policy, GitLab protection rules, and the contributor '
            'baseline block aligned with task/* -> integration/* -> submit/* -> dev -> master'
        ),
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
