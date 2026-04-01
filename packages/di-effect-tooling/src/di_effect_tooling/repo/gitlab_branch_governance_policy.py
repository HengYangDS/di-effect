"""GitLab branch governance policy helpers.

Responsibility: Load the tracked GitLab branch-governance contract.
Usage: Import policy constants and contributor-baseline rendering helpers.
Boundary: Parse policy TOML with strict validation and render Markdown only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.branch_promotion_policy import normalize_branch_name
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = ['render_gitlab_admin_baseline_markdown']

# ============================================================================
# Types and Constants
# ============================================================================

GITLAB_BRANCH_GOVERNANCE_POLICY_ENV = 'DI_EFFECT_GITLAB_BRANCH_GOVERNANCE_POLICY_PATH'
GITLAB_BRANCH_GOVERNANCE_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/gitlab_branch_governance.toml'
)
GITLAB_BRANCH_GOVERNANCE_POLICY_PATH = GITLAB_BRANCH_GOVERNANCE_POLICY_DEFAULT_PATH.as_posix()
GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_BEGIN = '<!-- gitlab-branch-governance:begin -->'
GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_END = '<!-- gitlab-branch-governance:end -->'

GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED = False
GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED = False
GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED = False
GITLAB_BRANCH_GOVERNANCE_REVIEW_APPROVAL_REQUIRED_INTO_INTEGRATION = False
GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH = ''
GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED = False
GITLAB_BRANCH_GOVERNANCE_INTEGRATION_ALLOWED_SOURCE_PREFIXES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY = ''
GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED = False
GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED = False
GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES: Tuple[str, ...] = ()
GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY = ''
GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED = False
GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS = False
GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED = False
GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY = ''
GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY = ''

# ============================================================================
# Public API
# ============================================================================


def render_gitlab_admin_baseline_markdown() -> str:
    """Render the checked contributor-facing GitLab admin baseline block."""
    task_patterns = _format_prefix_patterns(GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES)
    proof_patterns = _format_prefix_patterns(GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES)
    review_patterns = _format_prefix_patterns(GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES)
    integration_branches = _format_code_list(GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES)
    release_branches = _format_code_list(GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES)
    release_sources = _format_code_list(GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES)
    lines = [
        '- Canonical contract: `{0}`.'.format(GITLAB_BRANCH_GOVERNANCE_POLICY_PATH),
        '- Validate locally: `python -m scripts.checks.check_gitlab_branch_governance_contract`.',
        (
            '- Protect local-only execution branches {0} with no developer push and no merge. '
            'Those branches are local execution state and stay off the canonical remote.'
        ).format(task_patterns),
        (
            '- Protect local-only proof branches {0} with no developer push and no merge. '
            'Those branches are local proof state and stay off the canonical remote.'
        ).format(proof_patterns),
        (
            '- Keep {0} as the only developer-publishable review branch surface. Developers may '
            'push it, but merging {0} into `{1}` still requires `{2}` authority and approval.'
        ).format(
            review_patterns,
            GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH,
            GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY,
        ),
        (
            '- Protect integration branches {0} with no direct push. The canonical shared branch '
            'is `{1}`; allow merges only from {2}, set merge authority to `{3}`, and require '
            'approval.'
        ).format(
            integration_branches,
            GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH,
            review_patterns,
            GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY,
        ),
        (
            '- Protect release branches {0} with no direct push. Allow merges only from {1}, set '
            'merge authority to `{2}`, and require approval.'
        ).format(
            release_branches,
            release_sources,
            GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY,
        ),
        (
            '- Enable merge checks that are edition-agnostic: pipeline must pass, discussions '
            'must be resolved, squash-on-merge is `{0}`, and source-branch deletion is `{1}`.'
        ).format(
            GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY,
            GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY,
        ),
    ]
    return '\n'.join(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_bool(raw: object, *, label: str) -> bool:
    """Return one required boolean from policy payload."""
    if not isinstance(raw, bool):
        raise TypeError(f'Expected {label} bool, got {type(raw).__name__}')
    return raw


def _as_string(raw: object, *, label: str) -> str:
    """Return one normalized non-empty string from policy payload."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_branch_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    """Return normalized tuple of non-empty branch names."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = normalize_branch_name(item)
        if token:
            values.append(token)
    if not values:
        raise ValueError(f'{label} must contain at least one non-empty branch')
    return tuple(values)


def _normalize_branch_prefix(raw: object, *, label: str) -> str:
    """Return one canonical branch-role prefix ending in ``/``."""
    token = _as_string(raw, label=label)
    normalized = normalize_branch_name(token).strip().strip('/')
    if not normalized:
        raise ValueError(f'{label} must contain a non-empty branch prefix')
    return '{0}/'.format(normalized)


def _as_prefix_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    """Return normalized tuple of branch-role prefixes."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        values.append(_normalize_branch_prefix(item, label=label))
    if not values:
        raise ValueError(f'{label} must contain at least one prefix')
    if len(set(values)) != len(values):
        raise ValueError(f'{label} must not contain duplicate prefixes')
    return tuple(values)


def _format_code_list(values: Tuple[str, ...]) -> str:
    """Render one tuple of tokens as inline code list."""
    return ', '.join('`{0}`'.format(value) for value in values)


def _format_prefix_patterns(prefixes: Tuple[str, ...]) -> str:
    """Render branch-role prefixes as glob-like patterns."""
    patterns = tuple('{0}*'.format(prefix) for prefix in prefixes)
    return _format_code_list(patterns)


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants."""
    global GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_REVIEW_APPROVAL_REQUIRED_INTO_INTEGRATION  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_INTEGRATION_ALLOWED_SOURCE_PREFIXES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY  # noqa: PLW0603
    global GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY  # noqa: PLW0603

    local_only = payload['local_only']
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES = _as_prefix_tuple(
        local_only['task_prefixes'],
        label='local_only.task_prefixes',
    )
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES = _as_prefix_tuple(
        local_only['proof_prefixes'],
        label='local_only.proof_prefixes',
    )
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED = _as_bool(
        local_only['remote_push_allowed'],
        label='local_only.remote_push_allowed',
    )
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED = _as_bool(
        local_only['remote_merge_allowed'],
        label='local_only.remote_merge_allowed',
    )

    review = payload['review']
    GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES = _as_prefix_tuple(
        review['prefixes'],
        label='review.prefixes',
    )
    GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED = _as_bool(
        review['developer_push_allowed'],
        label='review.developer_push_allowed',
    )
    GITLAB_BRANCH_GOVERNANCE_REVIEW_APPROVAL_REQUIRED_INTO_INTEGRATION = _as_bool(
        review['approval_required_into_integration'],
        label='review.approval_required_into_integration',
    )

    integration = payload['integration']
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES = _as_branch_tuple(
        integration['branches'],
        label='integration.branches',
    )
    GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH = normalize_branch_name(
        _as_string(
            integration['canonical_branch'],
            label='integration.canonical_branch',
        )
    )
    if GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH not in (
        GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES
    ):
        raise ValueError('integration.canonical_branch must be listed in integration.branches')
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED = _as_bool(
        integration['direct_push_allowed'],
        label='integration.direct_push_allowed',
    )
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_ALLOWED_SOURCE_PREFIXES = _as_prefix_tuple(
        integration['allowed_source_prefixes'],
        label='integration.allowed_source_prefixes',
    )
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY = _as_string(
        integration['merge_authority'],
        label='integration.merge_authority',
    )
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED = _as_bool(
        integration['approval_required'],
        label='integration.approval_required',
    )

    release = payload['release']
    GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES = _as_branch_tuple(
        release['branches'],
        label='release.branches',
    )
    GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED = _as_bool(
        release['direct_push_allowed'],
        label='release.direct_push_allowed',
    )
    GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES = _as_branch_tuple(
        release['allowed_source_branches'],
        label='release.allowed_source_branches',
    )
    GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY = _as_string(
        release['merge_authority'],
        label='release.merge_authority',
    )
    GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED = _as_bool(
        release['approval_required'],
        label='release.approval_required',
    )

    merge_checks = payload['merge_checks']
    GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS = _as_bool(
        merge_checks['pipeline_must_pass'],
        label='merge_checks.pipeline_must_pass',
    )
    GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED = _as_bool(
        merge_checks['discussions_must_be_resolved'],
        label='merge_checks.discussions_must_be_resolved',
    )
    GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY = _as_string(
        merge_checks['squash_policy'],
        label='merge_checks.squash_policy',
    )
    GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY = _as_string(
        merge_checks['delete_source_branch_policy'],
        label='merge_checks.delete_source_branch_policy',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=GITLAB_BRANCH_GOVERNANCE_POLICY_ENV,
    default_rel=GITLAB_BRANCH_GOVERNANCE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
