"""GitLab branch governance policy helpers.

Responsibility: Load the tracked GitLab branch-governance contract and render local admin exports.
Usage: Import policy constants, export renderers, and package-owned CLI helpers.
Boundary: Parse policy TOML with strict validation and render local JSON/Markdown export content.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_tooling.repo.branch_naming import normalize_branch_name
from di_effect_tooling.repo.branch_naming import normalize_branch_prefix
from di_effect_tooling.repo.branch_naming import normalize_branch_tuple
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED: bool
    GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED: bool
    GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED: bool
    GITLAB_BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED: bool
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH: str
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED: bool
    GITLAB_BRANCH_INTEGRATION_SOURCE_PREFIXES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY: str
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED: bool
    GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED: bool
    GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY: str
    GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED: bool
    GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS: bool
    GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED: bool
    GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY: str
    GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY: str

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
GITLAB_BRANCH_GOVERNANCE_EXPORT_COMMAND = build_command_plane_tool_text('repo.branch.gitlab-admin')
GITLAB_BRANCH_GOVERNANCE_VALIDATE_COMMAND = build_command_plane_tool_text(
    'repo.branch.gitlab-governance'
)
_PUBLIC_POLICY_ATTRIBUTE_NAMES = (
    'GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES',
    'GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES',
    'GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_PUSH_ALLOWED',
    'GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_REMOTE_MERGE_ALLOWED',
    'GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES',
    'GITLAB_BRANCH_GOVERNANCE_REVIEW_DEVELOPER_PUSH_ALLOWED',
    'GITLAB_BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES',
    'GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_DIRECT_PUSH_ALLOWED',
    'GITLAB_BRANCH_INTEGRATION_SOURCE_PREFIXES',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED',
    'GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS',
    'GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED',
    'GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY',
    'GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY',
)
_SUPPORTED_EXPORT_FORMATS = ('markdown', 'json')

# ============================================================================
# Public API
# ============================================================================


def render_gitlab_admin_baseline_markdown() -> str:
    """Render the checked contributor-facing GitLab admin baseline block."""
    payload = build_gitlab_admin_baseline_payload()
    task_patterns = _format_code_list(tuple(payload['local_only']['task_patterns']))
    proof_patterns = _format_code_list(tuple(payload['local_only']['proof_patterns']))
    review_patterns = _format_code_list(tuple(payload['review']['patterns']))
    integration_branches = _format_code_list(tuple(payload['integration']['branches']))
    release_branches = _format_code_list(tuple(payload['release']['branches']))
    release_sources = _format_code_list(tuple(payload['release']['allowed_source_branches']))
    lines = [
        '- Canonical contract: `{}`.'.format(payload['meta']['policy_path']),
        '- Validate locally: `{}`.'.format(payload['meta']['validation_command']),
        '- Export locally: `{} --format markdown|json [--output <path>]`.'.format(
            payload['meta']['export_command']
        ),
        (
            f'- Protect local-only execution branches {task_patterns} with no developer push and no merge. '
            'Those branches are local execution state and stay off the canonical remote.'
        ),
        (
            f'- Protect local-only proof branches {proof_patterns} with no developer push and no merge. '
            'Those branches are local proof state and stay off the canonical remote.'
        ),
        (
            '- Keep {0} as the only developer-publishable review branch surface. Developers may '
            'push it, but merging {0} into `{1}` still requires `{2}` authority and approval.'
        ).format(
            review_patterns,
            payload['review']['target_integration_branch'],
            payload['review']['target_merge_authority'],
        ),
        (
            '- Protect integration branches {} with no direct push. The canonical shared branch '
            'is `{}`; allow merges only from {}, set merge authority to `{}`, and require '
            'approval.'
        ).format(
            integration_branches,
            payload['integration']['canonical_branch'],
            review_patterns,
            payload['integration']['merge_authority'],
        ),
        (
            '- Protect release branches {} with no direct push. Allow merges only from {}, set '
            'merge authority to `{}`, and require approval.'
        ).format(
            release_branches,
            release_sources,
            payload['release']['merge_authority'],
        ),
        (
            '- Enable merge checks that are edition-agnostic: pipeline must pass, discussions '
            'must be resolved, squash-on-merge is `{}`, and source-branch deletion is `{}`.'
        ).format(
            payload['merge_checks']['squash_policy'],
            payload['merge_checks']['delete_source_branch_policy'],
        ),
    ]
    return '\n'.join(lines)


def build_gitlab_admin_baseline_payload() -> dict:
    """Return one JSON-serializable GitLab admin payload derived from policy."""
    policy = _default_policy_values()
    return {
        'meta': {
            'policy_path': GITLAB_BRANCH_GOVERNANCE_POLICY_PATH,
            'validation_command': GITLAB_BRANCH_GOVERNANCE_VALIDATE_COMMAND,
            'export_command': GITLAB_BRANCH_GOVERNANCE_EXPORT_COMMAND,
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
    }


def render_gitlab_admin_checklist_markdown() -> str:
    """Render one operator-facing GitLab admin checklist from policy state."""
    payload = build_gitlab_admin_baseline_payload()
    review = payload['review']
    integration = payload['integration']
    release = payload['release']
    merge_checks = payload['merge_checks']
    lines = [
        '# GitLab Branch Governance Admin Checklist',
        '',
        '- Canonical contract: `{}`'.format(payload['meta']['policy_path']),
        '- Validation command: `{}`'.format(payload['meta']['validation_command']),
        '- Export command: `{}`'.format(payload['meta']['export_command']),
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
            _bool_word(review['developer_push_allowed']),
            review['target_integration_branch'],
            review['target_merge_authority'],
            _bool_word(review['approval_required_into_integration']),
        ),
        '',
        '## Integration Branches',
        '',
        (
            '- Branches: {}; canonical = `{}`; direct push = {}; allowed MR sources = {}; '
            'merge authority = `{}`; approval required = {}.'
        ).format(
            _format_code_list(tuple(integration['branches'])),
            integration['canonical_branch'],
            _bool_word(integration['direct_push_allowed']),
            _format_code_list(tuple(integration['allowed_source_patterns'])),
            integration['merge_authority'],
            _bool_word(integration['approval_required']),
        ),
        '',
        '## Release Branches',
        '',
        (
            '- Branches: {}; direct push = {}; allowed MR sources = {}; merge authority = '
            '`{}`; approval required = {}.'
        ).format(
            _format_code_list(tuple(release['branches'])),
            _bool_word(release['direct_push_allowed']),
            _format_code_list(tuple(release['allowed_source_branches'])),
            release['merge_authority'],
            _bool_word(release['approval_required']),
        ),
        '',
        '## Merge Checks',
        '',
        '- Pipeline must pass: {}.'.format(_bool_word(merge_checks['pipeline_must_pass'])),
        '- Discussions must be resolved: {}.'.format(
            _bool_word(merge_checks['discussions_must_be_resolved'])
        ),
        '- Squash policy: `{}`.'.format(merge_checks['squash_policy']),
        '- Delete source branch policy: `{}`.'.format(merge_checks['delete_source_branch_policy']),
    ]
    return '\n'.join(lines)


def render_gitlab_admin_export(format_name: str) -> str:
    """Render one GitLab admin export in the selected format."""
    export_format = _normalize_export_format(format_name)
    if export_format == 'markdown':
        return render_gitlab_admin_checklist_markdown().rstrip('\n') + '\n'
    payload = _json_value(build_gitlab_admin_baseline_payload())
    return dump_json_document(payload, indent=2, sort_keys=True) + '\n'


def resolve_gitlab_admin_output_path(root: Path, output: Path | None) -> Path | None:
    """Resolve one optional output path relative to repo root."""
    return None if output is None else output if output.is_absolute() else (root / output).resolve()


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


def _as_prefix_tuple(raw: object, *, label: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = tuple(
        normalize_branch_prefix(require_string(item, field=label), label=label) for item in raw
    )
    if not values:
        raise ValueError(f'{label} must contain at least one prefix')
    if len(set(values)) != len(values):
        raise ValueError(f'{label} must not contain duplicate prefixes')
    return values


def _bind_tuple_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
    prefix: bool = False,
) -> None:
    for target_name, key in bindings:
        label = f'{section}.{key}'
        namespace[target_name] = (
            _as_prefix_tuple(table[key], label=label)
            if prefix
            else normalize_branch_tuple(table[key], label=label)
        )


def _format_code_list(values: tuple[str, ...]) -> str:
    return ', '.join(f'`{value}`' for value in values)


def _pattern_list(prefixes: tuple[str, ...]) -> list[str]:
    return [f'{prefix}*' for prefix in prefixes]


def _policy_payload_section(
    policy: dict[str, object],
    fields: tuple[tuple[str, str, str], ...],
    extras: tuple[tuple[str, object], ...] = (),
) -> dict[str, object]:
    payload: dict[str, object] = {}
    for output_key, value_kind, policy_key in fields:
        value = policy[_policy_key(policy_key)]
        if value_kind == 'patterns':
            payload[output_key] = _pattern_list(cast(tuple[str, ...], value))
        elif value_kind == 'list':
            payload[output_key] = list(cast(tuple[str, ...], value))
        elif value_kind == 'bool':
            payload[output_key] = cast(bool, value)
        elif value_kind == 'str':
            payload[output_key] = cast(str, value)
        else:
            raise ValueError(f'unsupported GitLab policy payload field kind: {value_kind}')
    payload.update(extras)
    return payload


def _policy_key(name: str) -> str:
    if name.startswith('GITLAB_'):
        return name
    return f'GITLAB_{name}' if name.startswith('BRANCH_') else f'GITLAB_BRANCH_GOVERNANCE_{name}'


def _bool_word(value: bool) -> str:
    return 'yes' if value else 'no'


def _policy_table(payload: dict[str, object], key: str) -> dict[str, object]:
    raw = payload[key]
    if not isinstance(raw, Mapping):
        raise TypeError(f'Expected {key} table, got {type(raw).__name__}')
    return {str(table_key): value for table_key, value in raw.items()}


def _policy_bindings(bindings: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    return tuple((_policy_key(target_name), key) for target_name, key in bindings)


def _bind_policy_table_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    prefixes: tuple[tuple[str, str], ...] = (),
    branches: tuple[tuple[str, str], ...] = (),
    bools: tuple[tuple[str, str], ...] = (),
    strings: tuple[tuple[str, str], ...] = (),
) -> None:
    for bindings, prefix in ((prefixes, True), (branches, False)):
        if bindings:
            _bind_tuple_fields(
                namespace,
                table,
                section=section,
                bindings=_policy_bindings(bindings),
                prefix=prefix,
            )
    for bindings, binder in ((bools, bind_bool_fields), (strings, bind_string_fields)):
        if bindings:
            binder(namespace, table, section=section, bindings=_policy_bindings(bindings))


def _apply_payload(
    namespace_or_payload: dict[str, object],
    payload: dict[str, object] | None = None,
) -> None:
    namespace: dict[str, object] = globals() if payload is None else namespace_or_payload
    policy_payload = namespace_or_payload if payload is None else payload
    local_only = _policy_table(policy_payload, 'local_only')
    _bind_policy_table_fields(
        namespace,
        local_only,
        section='local_only',
        prefixes=(
            ('LOCAL_ONLY_TASK_PREFIXES', 'task_prefixes'),
            ('LOCAL_ONLY_PROOF_PREFIXES', 'proof_prefixes'),
        ),
        bools=(
            ('LOCAL_ONLY_REMOTE_PUSH_ALLOWED', 'remote_push_allowed'),
            ('LOCAL_ONLY_REMOTE_MERGE_ALLOWED', 'remote_merge_allowed'),
        ),
    )

    review = _policy_table(policy_payload, 'review')
    _bind_policy_table_fields(
        namespace,
        review,
        section='review',
        prefixes=(('REVIEW_PREFIXES', 'prefixes'),),
        bools=(
            ('REVIEW_DEVELOPER_PUSH_ALLOWED', 'developer_push_allowed'),
            ('BRANCH_REVIEW_INTEGRATION_APPROVAL_REQUIRED', 'approval_required_into_integration'),
        ),
    )

    integration = _policy_table(policy_payload, 'integration')
    _bind_policy_table_fields(
        namespace,
        integration,
        section='integration',
        branches=(('INTEGRATION_BRANCHES', 'branches'),),
    )
    canonical_integration_branch = normalize_branch_name(
        require_string(
            integration['canonical_branch'],
            field='integration.canonical_branch',
        )
    )
    namespace['GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH'] = (
        canonical_integration_branch
    )
    integration_branches = cast(
        tuple[str, ...],
        namespace['GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES'],
    )
    if canonical_integration_branch not in integration_branches:
        raise ValueError('integration.canonical_branch must be listed in integration.branches')
    _bind_policy_table_fields(
        namespace,
        integration,
        section='integration',
        prefixes=(('BRANCH_INTEGRATION_SOURCE_PREFIXES', 'allowed_source_prefixes'),),
        bools=(
            ('INTEGRATION_DIRECT_PUSH_ALLOWED', 'direct_push_allowed'),
            ('INTEGRATION_APPROVAL_REQUIRED', 'approval_required'),
        ),
        strings=(('INTEGRATION_MERGE_AUTHORITY', 'merge_authority'),),
    )

    release = _policy_table(policy_payload, 'release')
    _bind_policy_table_fields(
        namespace,
        release,
        section='release',
        branches=(
            ('RELEASE_BRANCHES', 'branches'),
            ('RELEASE_ALLOWED_SOURCE_BRANCHES', 'allowed_source_branches'),
        ),
        bools=(
            ('RELEASE_DIRECT_PUSH_ALLOWED', 'direct_push_allowed'),
            ('RELEASE_APPROVAL_REQUIRED', 'approval_required'),
        ),
        strings=(('RELEASE_MERGE_AUTHORITY', 'merge_authority'),),
    )

    merge_checks = _policy_table(policy_payload, 'merge_checks')
    _bind_policy_table_fields(
        namespace,
        merge_checks,
        section='merge_checks',
        bools=(
            ('PIPELINE_MUST_PASS', 'pipeline_must_pass'),
            ('DISCUSSIONS_MUST_BE_RESOLVED', 'discussions_must_be_resolved'),
        ),
        strings=(
            ('SQUASH_POLICY', 'squash_policy'),
            ('DELETE_SOURCE_BRANCH_POLICY', 'delete_source_branch_policy'),
        ),
    )


# ============================================================================
# Module State
# ============================================================================

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=_PUBLIC_POLICY_ATTRIBUTE_NAMES,
    env_key=GITLAB_BRANCH_GOVERNANCE_POLICY_ENV,
    default_rel=GITLAB_BRANCH_GOVERNANCE_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
