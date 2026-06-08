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

import di_effect_tooling.repo.policy.checks.governance.gitlab.admin_projection as admin_projection
import di_effect_tooling.repo.policy.checks.governance.gitlab.remote_observation as remote_observation
from di_effect_tooling.repo.branch_naming import normalize_branch_name
from di_effect_tooling.repo.branch_naming import normalize_branch_prefix
from di_effect_tooling.repo.branch_naming import normalize_branch_tuple
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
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
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED: bool
    GITLAB_BRANCH_INTEGRATION_SOURCE_PREFIXES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY: str
    GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED: bool
    GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED: bool
    GITLAB_BRANCH_GOVERNANCE_RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED: bool
    GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY: str
    GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED: bool
    GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS: bool
    GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED: bool
    GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY: str
    GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY: str
    GITLAB_BRANCH_GOVERNANCE_PROJECT_DEFAULT_BRANCH: str
    GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_FEATURE_FLAGS: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_URL_FIELDS: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_PROJECT_LICENSE_KEY: str
    GITLAB_BRANCH_GOVERNANCE_PROJECT_COMMIT_SIGNATURE_STATUS: str
    GITLAB_BRANCH_GOVERNANCE_PROJECT_ACCEPTED_SIGNATURE_TYPES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_PROJECT_UNVERIFIED_TRIAGE_SURFACES: tuple[str, ...]
    GITLAB_BRANCH_GOVERNANCE_REMOTE_DEVELOPER_ACCESS_LEVEL_MAX: int
    GITLAB_BRANCH_GOVERNANCE_REMOTE_MAINTAINER_ACCESS_LEVEL: int
    GITLAB_BRANCH_GOVERNANCE_REMOTE_FORCE_PUSH_ALLOWED: bool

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
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
    'GITLAB_BRANCH_INTEGRATION_SOURCE_PREFIXES',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MERGE_AUTHORITY',
    'GITLAB_BRANCH_GOVERNANCE_INTEGRATION_APPROVAL_REQUIRED',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_DIRECT_PUSH_ALLOWED',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_MERGE_AUTHORITY',
    'GITLAB_BRANCH_GOVERNANCE_RELEASE_APPROVAL_REQUIRED',
    'GITLAB_BRANCH_GOVERNANCE_PIPELINE_MUST_PASS',
    'GITLAB_BRANCH_GOVERNANCE_DISCUSSIONS_MUST_BE_RESOLVED',
    'GITLAB_BRANCH_GOVERNANCE_SQUASH_POLICY',
    'GITLAB_BRANCH_GOVERNANCE_DELETE_SOURCE_BRANCH_POLICY',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_DEFAULT_BRANCH',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_FEATURE_FLAGS',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_URL_FIELDS',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_LICENSE_KEY',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_COMMIT_SIGNATURE_STATUS',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_ACCEPTED_SIGNATURE_TYPES',
    'GITLAB_BRANCH_GOVERNANCE_PROJECT_UNVERIFIED_TRIAGE_SURFACES',
    'GITLAB_BRANCH_GOVERNANCE_REMOTE_DEVELOPER_ACCESS_LEVEL_MAX',
    'GITLAB_BRANCH_GOVERNANCE_REMOTE_MAINTAINER_ACCESS_LEVEL',
    'GITLAB_BRANCH_GOVERNANCE_REMOTE_FORCE_PUSH_ALLOWED',
)

# ============================================================================
# Public API
# ============================================================================


def render_gitlab_admin_baseline_markdown() -> str:
    """Render the checked contributor-facing GitLab admin baseline block."""
    return admin_projection.render_gitlab_admin_baseline_markdown(
        build_gitlab_admin_baseline_payload()
    )


def build_gitlab_admin_baseline_payload() -> admin_projection.GitLabAdminPayload:
    """Return one JSON-serializable GitLab admin payload derived from policy."""
    return admin_projection.build_gitlab_admin_baseline_payload(
        _default_policy_values(),
        policy_path=GITLAB_BRANCH_GOVERNANCE_POLICY_PATH,
        validation_command=GITLAB_BRANCH_GOVERNANCE_VALIDATE_COMMAND,
        export_command=GITLAB_BRANCH_GOVERNANCE_EXPORT_COMMAND,
    )


def render_gitlab_admin_checklist_markdown() -> str:
    """Render one operator-facing GitLab admin checklist from policy state."""
    return admin_projection.render_gitlab_admin_checklist_markdown(
        build_gitlab_admin_baseline_payload()
    )


def render_gitlab_admin_export(format_name: str) -> str:
    """Render one GitLab admin export in the selected format."""
    return admin_projection.render_gitlab_admin_export(
        build_gitlab_admin_baseline_payload(),
        format_name,
    )


def resolve_gitlab_admin_output_path(root: Path, output: Path | None) -> Path | None:
    """Resolve one optional output path relative to repo root."""
    return None if output is None else output if output.is_absolute() else (root / output).resolve()


def read_gitlab_observation_payload(path: Path) -> object:
    """Read one retained GitLab API payload JSON document."""
    return remote_observation.read_gitlab_observation_payload(path)


def validate_gitlab_remote_observation(
    *,
    project_payload: object | None = None,
    protected_branches_payload: object | None = None,
    commit_signature_payload: object | None = None,
    require_observation: bool = False,
) -> list[str]:
    """Validate optional read-only GitLab API observation payloads against policy."""
    return remote_observation.validate_gitlab_remote_observation(
        policy=build_gitlab_remote_observation_policy(),
        project_payload=project_payload,
        protected_branches_payload=protected_branches_payload,
        commit_signature_payload=commit_signature_payload,
        require_observation=require_observation,
    )


def build_gitlab_remote_observation_policy() -> remote_observation.GitLabRemoteObservationPolicy:
    """Return the typed policy used to interpret retained GitLab API payloads."""
    values = _default_policy_values()
    return remote_observation.GitLabRemoteObservationPolicy(
        canonical_integration_branch=cast(
            'str',
            values['GITLAB_BRANCH_GOVERNANCE_CANONICAL_INTEGRATION_BRANCH'],
        ),
        integration_branches=cast(
            'tuple[str, ...]',
            values['GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES'],
        ),
        release_branches=cast(
            'tuple[str, ...]', values['GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES']
        ),
        integration_maintainer_closeout_push_allowed=(
            cast(
                'bool',
                values['GITLAB_BRANCH_GOVERNANCE_INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED'],
            )
        ),
        release_maintainer_closeout_push_allowed=(
            cast(
                'bool',
                values['GITLAB_BRANCH_GOVERNANCE_RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED'],
            )
        ),
        project_default_branch=cast(
            'str',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_DEFAULT_BRANCH'],
        ),
        project_required_feature_flags=cast(
            'tuple[str, ...]',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_FEATURE_FLAGS'],
        ),
        project_required_url_fields=cast(
            'tuple[str, ...]',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_REQUIRED_URL_FIELDS'],
        ),
        project_license_key=cast(
            'str',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_LICENSE_KEY'],
        ),
        project_commit_signature_status=cast(
            'str',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_COMMIT_SIGNATURE_STATUS'],
        ),
        project_accepted_signature_types=cast(
            'tuple[str, ...]',
            values['GITLAB_BRANCH_GOVERNANCE_PROJECT_ACCEPTED_SIGNATURE_TYPES'],
        ),
        remote_developer_access_level_max=cast(
            'int',
            values['GITLAB_BRANCH_GOVERNANCE_REMOTE_DEVELOPER_ACCESS_LEVEL_MAX'],
        ),
        remote_maintainer_access_level=cast(
            'int',
            values['GITLAB_BRANCH_GOVERNANCE_REMOTE_MAINTAINER_ACCESS_LEVEL'],
        ),
        remote_force_push_allowed=cast(
            'bool',
            values['GITLAB_BRANCH_GOVERNANCE_REMOTE_FORCE_PUSH_ALLOWED'],
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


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


def _as_string_tuple(raw: object, *, label: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = tuple(require_string(item, field=label) for item in raw)
    if not values:
        raise ValueError(f'{label} must contain at least one value')
    if len(set(values)) != len(values):
        raise ValueError(f'{label} must not contain duplicate values')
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


def _bind_string_tuple_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    for target_name, key in bindings:
        namespace[target_name] = _as_string_tuple(table[key], label=f'{section}.{key}')


def _policy_key(name: str) -> str:
    if name.startswith('GITLAB_'):
        return name
    return f'GITLAB_{name}' if name.startswith('BRANCH_') else f'GITLAB_BRANCH_GOVERNANCE_{name}'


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


def _bind_policy_string_tuple_fields(
    namespace: dict,
    table: dict,
    *,
    section: str,
    bindings: tuple[tuple[str, str], ...],
) -> None:
    if bindings:
        _bind_string_tuple_fields(
            namespace,
            table,
            section=section,
            bindings=_policy_bindings(bindings),
        )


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
        'tuple[str, ...]',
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
            (
                'INTEGRATION_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
                'maintainer_closeout_push_allowed',
            ),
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
            (
                'RELEASE_MAINTAINER_CLOSEOUT_PUSH_ALLOWED',
                'maintainer_closeout_push_allowed',
            ),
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

    project_surface = _policy_table(policy_payload, 'project_surface')
    _bind_policy_table_fields(
        namespace,
        project_surface,
        section='project_surface',
        strings=(
            ('PROJECT_DEFAULT_BRANCH', 'default_branch'),
            ('PROJECT_LICENSE_KEY', 'license_key'),
            ('PROJECT_COMMIT_SIGNATURE_STATUS', 'commit_signature_status'),
        ),
    )
    _bind_policy_string_tuple_fields(
        namespace,
        project_surface,
        section='project_surface',
        bindings=(
            ('PROJECT_REQUIRED_FEATURE_FLAGS', 'required_feature_flags'),
            ('PROJECT_REQUIRED_URL_FIELDS', 'required_url_fields'),
            ('PROJECT_ACCEPTED_SIGNATURE_TYPES', 'accepted_signature_types'),
            ('PROJECT_UNVERIFIED_TRIAGE_SURFACES', 'unverified_triage_surfaces'),
        ),
    )

    remote_observation = _policy_table(policy_payload, 'remote_observation')
    bind_int_fields(
        namespace,
        remote_observation,
        section='remote_observation',
        bindings=(
            (
                'GITLAB_BRANCH_GOVERNANCE_REMOTE_DEVELOPER_ACCESS_LEVEL_MAX',
                'developer_access_level_max',
                0,
            ),
            (
                'GITLAB_BRANCH_GOVERNANCE_REMOTE_MAINTAINER_ACCESS_LEVEL',
                'maintainer_access_level',
                0,
            ),
        ),
    )
    bind_bool_fields(
        namespace,
        remote_observation,
        section='remote_observation',
        bindings=(('GITLAB_BRANCH_GOVERNANCE_REMOTE_FORCE_PUSH_ALLOWED', 'force_push_allowed'),),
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
