"""GitLab governance admin projection rendering.

Responsibility: render GitLab governance policy payloads into local JSON and Markdown projections.
Usage: call from the GitLab branch governance policy owner after loading tracked policy values.
Boundary: projection formatting only; this module does not load TOML or validate remote evidence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document

if TYPE_CHECKING:
    from collections.abc import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

type GitLabAdminPayload = dict[str, dict[str, object]]

_SUPPORTED_EXPORT_FORMATS = ('markdown', 'json')

# ============================================================================
# Public API
# ============================================================================


def build_gitlab_admin_baseline_payload(
    policy: dict[str, object],
    *,
    policy_path: str,
    validation_command: str,
    export_command: str,
) -> GitLabAdminPayload:
    """Return one JSON-serializable GitLab admin payload derived from policy."""
    return {
        'meta': {
            'policy_path': policy_path,
            'validation_command': validation_command,
            'export_command': export_command,
        },
        'local_only': _policy_payload_section(
            policy,
            (
                ('task_patterns', 'patterns', 'LOCAL_ONLY_TASK_PREFIXES'),
                ('proof_patterns', 'patterns', 'LOCAL_ONLY_PROOF_PREFIXES'),
                ('remote_push_allowed', 'bool', 'LOCAL_ONLY_REMOTE_PUSH_ALLOWED'),
                ('remote_merge_allowed', 'bool', 'LOCAL_ONLY_REMOTE_MERGE_ALLOWED'),
            ),
            (('task_purpose', 'local execution state'), ('proof_purpose', 'local proof state')),
        ),
        'review': _policy_payload_section(
            policy,
            (
                ('patterns', 'patterns', 'REVIEW_PREFIXES'),
                ('developer_push_allowed', 'bool', 'REVIEW_DEVELOPER_PUSH_ALLOWED'),
                (
                    'approval_required_into_integration',
                    'bool',
                    'BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED',
                ),
                ('target_integration_branch', 'str', 'CANONICAL_INTEGRATION_BRANCH'),
                ('target_merge_authority', 'str', 'INTEGRATION_MERGE_AUTHORITY'),
            ),
            (('purpose', 'developer-publishable review surface'),),
        ),
        'integration': _policy_payload_section(
            policy,
            (
                ('branches', 'list', 'INTEGRATION_BRANCHES'),
                ('canonical_branch', 'str', 'CANONICAL_INTEGRATION_BRANCH'),
                ('direct_push_allowed', 'bool', 'INTEGRATION_DIRECT_PUSH_ALLOWED'),
                (
                    'maintainer_closeout_push_allowed',
                    'bool',
                    'INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
                ),
                ('allowed_source_patterns', 'patterns', 'BRANCH_INTEGRATION_SOURCE_PREFIXES'),
                ('merge_authority', 'str', 'INTEGRATION_MERGE_AUTHORITY'),
                ('approval_required', 'bool', 'INTEGRATION_APPROVAL_REQUIRED'),
            ),
            (('purpose', 'shared integration branch'),),
        ),
        'release': _policy_payload_section(
            policy,
            (
                ('branches', 'list', 'RELEASE_BRANCHES'),
                ('direct_push_allowed', 'bool', 'RELEASE_DIRECT_PUSH_ALLOWED'),
                (
                    'maintainer_closeout_push_allowed',
                    'bool',
                    'RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
                ),
                ('allowed_source_branches', 'list', 'RELEASE_ALLOWED_SOURCE_BRANCHES'),
                ('merge_authority', 'str', 'RELEASE_MERGE_AUTHORITY'),
                ('approval_required', 'bool', 'RELEASE_APPROVAL_REQUIRED'),
            ),
            (('purpose', 'shared release branch'),),
        ),
        'merge_checks': _policy_payload_section(
            policy,
            (
                ('pipeline_must_pass', 'bool', 'PIPELINE_MUST_PASS'),
                (
                    'discussions_must_be_resolved',
                    'bool',
                    'DISCUSSIONS_MUST_BE_RESOLVED',
                ),
                ('squash_policy', 'str', 'SQUASH_POLICY'),
                ('delete_source_branch_policy', 'str', 'DELETE_SOURCE_BRANCH_POLICY'),
            ),
        ),
        'project_surface': _policy_payload_section(
            policy,
            (
                ('default_branch', 'str', 'PROJECT_DEFAULT_BRANCH'),
                ('required_feature_flags', 'list', 'PROJECT_REQUIRED_FEATURE_FLAGS'),
                ('required_url_fields', 'list', 'PROJECT_REQUIRED_URL_FIELDS'),
                ('license_key', 'str', 'PROJECT_LICENSE_KEY'),
                ('commit_signature_status', 'str', 'PROJECT_COMMIT_SIGNATURE_STATUS'),
                ('accepted_signature_types', 'list', 'PROJECT_ACCEPTED_SIGNATURE_TYPES'),
                ('unverified_triage_surfaces', 'list', 'PROJECT_UNVERIFIED_TRIAGE_SURFACES'),
            ),
        ),
        'remote_observation': _policy_payload_section(
            policy,
            (
                (
                    'developer_access_level_max',
                    'int',
                    'REMOTE_DEVELOPER_ACCESS_LEVEL_MAX',
                ),
                ('maintainer_access_level', 'int', 'REMOTE_MAINTAINER_ACCESS_LEVEL'),
                ('force_push_allowed', 'bool', 'REMOTE_FORCE_PUSH_ALLOWED'),
            ),
        ),
    }


def render_gitlab_admin_baseline_markdown(payload: GitLabAdminPayload) -> str:
    """Render the checked contributor-facing GitLab admin baseline block."""
    meta = payload['meta']
    local_only = payload['local_only']
    review = payload['review']
    integration = payload['integration']
    release = payload['release']
    merge_checks = payload['merge_checks']
    project_surface = payload['project_surface']
    task_patterns = _format_code_list(_string_tuple(local_only, 'task_patterns'))
    proof_patterns = _format_code_list(_string_tuple(local_only, 'proof_patterns'))
    review_patterns = _format_code_list(_string_tuple(review, 'patterns'))
    integration_branches = _format_code_list(_string_tuple(integration, 'branches'))
    release_branches = _format_code_list(_string_tuple(release, 'branches'))
    release_sources = _format_code_list(_string_tuple(release, 'allowed_source_branches'))
    lines = [
        '- Canonical contract: `{}`.'.format(_string_value(meta, 'policy_path')),
        '- Validate locally: `{}`.'.format(_string_value(meta, 'validation_command')),
        '- Export locally: `{} --format markdown|json [--output <path>]`.'.format(
            _string_value(meta, 'export_command')
        ),
        (
            f'- Protect local-only execution branches {task_patterns} with no developer push and '
            'no merge. Those branches are local execution state and stay off the canonical remote.'
        ),
        (
            f'- Protect local-only proof branches {proof_patterns} with no developer push and no '
            'merge. Those branches are local proof state and stay off the canonical remote.'
        ),
        (
            '- Keep {0} as the only developer-publishable review branch surface. Developers may '
            'push it, but merging {0} into `{1}` still requires `{2}` authority and approval.'
        ).format(
            review_patterns,
            _string_value(review, 'target_integration_branch'),
            _string_value(review, 'target_merge_authority'),
        ),
        (
            '- Protect integration branches {} with no direct push. The canonical shared branch '
            'is `{}`; maintainer closeout push is `{}`; allow merges only from {}, set merge '
            'authority to `{}`, and require approval.'
        ).format(
            integration_branches,
            _string_value(integration, 'canonical_branch'),
            _bool_word(_bool_value(integration, 'maintainer_closeout_push_allowed')),
            review_patterns,
            _string_value(integration, 'merge_authority'),
        ),
        (
            '- Protect release branches {} with no direct push. Maintainer closeout push is `{}`. '
            'Allow merges only from {}, set merge authority to `{}`, and require approval.'
        ).format(
            release_branches,
            _bool_word(_bool_value(release, 'maintainer_closeout_push_allowed')),
            release_sources,
            _string_value(release, 'merge_authority'),
        ),
        (
            '- Enable merge checks that are edition-agnostic: pipeline must pass, discussions '
            'must be resolved, squash-on-merge is `{}`, and source-branch deletion is `{}`.'
        ).format(
            _string_value(merge_checks, 'squash_policy'),
            _string_value(merge_checks, 'delete_source_branch_policy'),
        ),
        (
            '- Classify GitLab project-surface observations in this order: {}. Require default '
            'branch `{}`, license key `{}`, and commit signature status `{}` when retained API '
            'payloads are supplied.'
        ).format(
            _format_code_list(_string_tuple(project_surface, 'unverified_triage_surfaces')),
            _string_value(project_surface, 'default_branch'),
            _string_value(project_surface, 'license_key'),
            _string_value(project_surface, 'commit_signature_status'),
        ),
    ]
    return '\n'.join(lines)


def render_gitlab_admin_checklist_markdown(payload: GitLabAdminPayload) -> str:
    """Render one operator-facing GitLab admin checklist from policy state."""
    review = payload['review']
    integration = payload['integration']
    release = payload['release']
    merge_checks = payload['merge_checks']
    project_surface = payload['project_surface']
    lines = [
        '# GitLab Branch Governance Admin Checklist',
        '',
        '- Canonical contract: `{}`'.format(_string_value(payload['meta'], 'policy_path')),
        '- Validation command: `{}`'.format(_string_value(payload['meta'], 'validation_command')),
        '- Export command: `{}`'.format(_string_value(payload['meta'], 'export_command')),
        '',
        '## Local-Only Roles',
        '',
        '- `task/*`: remote push = no; remote merge = no; purpose = local execution state.',
        '- `integration/*`: remote push = no; remote merge = no; purpose = local proof state.',
        '',
        '## Review Surface',
        '',
        (
            '- `submit/*`: developer push = {}; target integration branch = `{}`; target merge '
            'authority = `{}`; approval into integration = {}.'
        ).format(
            _bool_word(_bool_value(review, 'developer_push_allowed')),
            _string_value(review, 'target_integration_branch'),
            _string_value(review, 'target_merge_authority'),
            _bool_word(_bool_value(review, 'approval_required_into_integration')),
        ),
        '',
        '## Integration Branches',
        '',
        (
            '- Branches: {}; canonical = `{}`; developer direct push = {}; maintainer closeout '
            'push = {}; allowed MR sources = {}; merge authority = `{}`; approval required = {}.'
        ).format(
            _format_code_list(_string_tuple(integration, 'branches')),
            _string_value(integration, 'canonical_branch'),
            _bool_word(_bool_value(integration, 'direct_push_allowed')),
            _bool_word(_bool_value(integration, 'maintainer_closeout_push_allowed')),
            _format_code_list(_string_tuple(integration, 'allowed_source_patterns')),
            _string_value(integration, 'merge_authority'),
            _bool_word(_bool_value(integration, 'approval_required')),
        ),
        '',
        '## Release Branches',
        '',
        (
            '- Branches: {}; developer direct push = {}; maintainer closeout push = {}; allowed MR '
            'sources = {}; merge authority = `{}`; approval required = {}.'
        ).format(
            _format_code_list(_string_tuple(release, 'branches')),
            _bool_word(_bool_value(release, 'direct_push_allowed')),
            _bool_word(_bool_value(release, 'maintainer_closeout_push_allowed')),
            _format_code_list(_string_tuple(release, 'allowed_source_branches')),
            _string_value(release, 'merge_authority'),
            _bool_word(_bool_value(release, 'approval_required')),
        ),
        '',
        '## Merge Checks',
        '',
        '- Pipeline must pass: {}.'.format(
            _bool_word(_bool_value(merge_checks, 'pipeline_must_pass'))
        ),
        '- Discussions must be resolved: {}.'.format(
            _bool_word(_bool_value(merge_checks, 'discussions_must_be_resolved'))
        ),
        '- Squash policy: `{}`.'.format(_string_value(merge_checks, 'squash_policy')),
        '- Delete source branch policy: `{}`.'.format(
            _string_value(merge_checks, 'delete_source_branch_policy')
        ),
        '',
        '## Project Surface Observation',
        '',
        '- Default branch: `{}`.'.format(_string_value(project_surface, 'default_branch')),
        '- License key: `{}`.'.format(_string_value(project_surface, 'license_key')),
        '- Commit signature status: `{}`.'.format(
            _string_value(project_surface, 'commit_signature_status')
        ),
        '- `Unverified` triage order: {}.'.format(
            _format_code_list(_string_tuple(project_surface, 'unverified_triage_surfaces'))
        ),
    ]
    return '\n'.join(lines)


def render_gitlab_admin_export(payload: GitLabAdminPayload, format_name: str) -> str:
    """Render one GitLab admin export in the selected format."""
    export_format = _normalize_export_format(format_name)
    if export_format == 'markdown':
        return render_gitlab_admin_checklist_markdown(payload).rstrip('\n') + '\n'
    json_payload = _json_value(payload)
    return dump_json_document(json_payload, indent=2, sort_keys=True) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _json_value(value: object) -> object:
    if isinstance(value, dict):
        return {str(key): _json_value(value[key]) for key in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _normalize_export_format(value: str) -> str:
    export_format = value.strip().lower()
    if export_format not in _SUPPORTED_EXPORT_FORMATS:
        message = 'unsupported format {!r}; expected one of: {}'.format(
            value, ', '.join(_SUPPORTED_EXPORT_FORMATS)
        )
        raise ValueError(message)
    return export_format


def _format_code_list(values: tuple[str, ...]) -> str:
    return ', '.join(f'`{value}`' for value in values)


def _pattern_list(prefixes: tuple[str, ...]) -> list[str]:
    return [f'{prefix}*' for prefix in prefixes]


def _bool_word(value: bool) -> str:
    return 'yes' if value else 'no'


def _bool_value(section: dict[str, object], key: str) -> bool:
    return cast('bool', section[key])


def _string_value(section: dict[str, object], key: str) -> str:
    return cast('str', section[key])


def _string_tuple(section: dict[str, object], key: str) -> tuple[str, ...]:
    return tuple(cast('Sequence[str]', section[key]))


def _policy_payload_section(
    policy: dict[str, object],
    fields: tuple[tuple[str, str, str], ...],
    extras: tuple[tuple[str, object], ...] = (),
) -> dict[str, object]:
    payload: dict[str, object] = {}
    for output_key, value_kind, policy_key in fields:
        value = policy[_policy_key(policy_key)]
        if value_kind == 'patterns':
            payload[output_key] = _pattern_list(cast('tuple[str, ...]', value))
        elif value_kind == 'list':
            payload[output_key] = list(cast('tuple[str, ...]', value))
        elif value_kind == 'bool':
            payload[output_key] = cast('bool', value)
        elif value_kind == 'str':
            payload[output_key] = cast('str', value)
        elif value_kind == 'int':
            payload[output_key] = cast('int', value)
        else:
            raise ValueError(f'unsupported GitLab policy payload field kind: {value_kind}')
    payload.update(extras)
    return payload


def _policy_key(name: str) -> str:
    if name.startswith('GITLAB_'):
        return name
    return f'GITLAB_{name}' if name.startswith('BRANCH_') else f'GITLAB_BRANCH_GOVERNANCE_{name}'
