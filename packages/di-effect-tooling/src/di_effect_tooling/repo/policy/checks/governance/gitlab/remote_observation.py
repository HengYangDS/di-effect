"""GitLab remote governance observation validation.

Responsibility: validate retained GitLab API payloads against tracked governance policy.
Usage: call from the GitLab governance checker after loading repo-owned policy values.
Boundary: read-only evidence validation; this module never mutates GitLab or defines policy truth.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class GitLabRemoteObservationPolicy:
    """Tracked policy values needed to interpret GitLab API observations."""

    canonical_integration_branch: str
    integration_branches: tuple[str, ...]
    release_branches: tuple[str, ...]
    integration_maintainer_closeout_push_allowed: bool
    release_maintainer_closeout_push_allowed: bool
    project_default_branch: str
    project_required_feature_flags: tuple[str, ...]
    project_required_url_fields: tuple[str, ...]
    project_license_key: str
    project_commit_signature_status: str
    project_accepted_signature_types: tuple[str, ...]
    remote_developer_access_level_max: int
    remote_maintainer_access_level: int
    remote_force_push_allowed: bool


def read_gitlab_observation_payload(path: Path) -> object:
    """Read one retained GitLab API payload JSON document."""
    return parse_json_document(read_text(path, encoding='utf-8'))


def validate_gitlab_remote_observation(
    *,
    policy: GitLabRemoteObservationPolicy,
    project_payload: object | None = None,
    protected_branches_payload: object | None = None,
    commit_signature_payload: object | None = None,
    require_observation: bool = False,
) -> list[str]:
    """Validate optional read-only GitLab API observation payloads against policy."""
    issues: list[str] = []
    if require_observation and project_payload is None:
        issues.append('project_metadata observation payload is required')
    if require_observation and protected_branches_payload is None:
        issues.append('branch_protection observation payload is required')
    if require_observation and commit_signature_payload is None:
        issues.append('commit_signature observation payload is required')
    if project_payload is not None:
        _validate_project_payload(policy, project_payload, issues)
    if protected_branches_payload is not None:
        _validate_protected_branches_payload(policy, protected_branches_payload, issues)
    if commit_signature_payload is not None:
        _validate_commit_signature_payload(policy, commit_signature_payload, issues)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _mapping_or_issue(
    value: object, *, surface: str, issues: list[str]
) -> dict[str, object] | None:
    if isinstance(value, Mapping):
        return {str(key): item for key, item in value.items()}
    issues.append(
        f'{surface} observation payload must be a JSON object, got {type(value).__name__}'
    )
    return None


def _sequence_or_issue(
    value: object,
    *,
    surface: str,
    issues: list[str],
) -> Sequence[object] | None:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return value
    issues.append(f'{surface} observation payload must be a JSON array, got {type(value).__name__}')
    return None


def _string_value(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    return value if isinstance(value, str) else ''


def _mapping_value(payload: Mapping[str, object], key: str) -> dict[str, object]:
    value = payload.get(key)
    if not isinstance(value, Mapping):
        return {}
    return {str(item_key): item for item_key, item in value.items()}


def _access_level_rows(value: object) -> tuple[dict[str, object], ...]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return ()
    rows = []
    for item in value:
        if isinstance(item, Mapping):
            rows.append({str(key): row_value for key, row_value in item.items()})
    return tuple(rows)


def _access_level(row: Mapping[str, object]) -> int | None:
    value = row.get('access_level')
    return value if isinstance(value, int) else None


def _validate_project_payload(
    policy: GitLabRemoteObservationPolicy,
    payload: object,
    issues: list[str],
) -> None:
    project = _mapping_or_issue(payload, surface='project_metadata', issues=issues)
    if project is None:
        return

    actual_default = _string_value(project, 'default_branch')
    if actual_default != policy.project_default_branch:
        issues.append(
            f'project_metadata.default_branch must equal {policy.project_default_branch!r}, got '
            f'{actual_default or "<missing>"!r}'
        )

    for feature_flag in policy.project_required_feature_flags:
        if project.get(feature_flag) is not True:
            issues.append(f'project_metadata.{feature_flag} must be true')

    for url_field in policy.project_required_url_fields:
        if not _string_value(project, url_field):
            issues.append(f'project_metadata.{url_field} must be present')

    license_payload = _mapping_value(project, 'license')
    actual_license_key = _string_value(license_payload, 'key')
    if actual_license_key != policy.project_license_key:
        issues.append(
            f'license_detection.key must equal {policy.project_license_key!r}, got '
            f'{actual_license_key or "<missing>"!r}'
        )


def _validate_protected_branches_payload(
    policy: GitLabRemoteObservationPolicy,
    payload: object,
    issues: list[str],
) -> None:
    branch_rows = _sequence_or_issue(payload, surface='branch_protection', issues=issues)
    if branch_rows is None:
        return

    branches: dict[str, dict[str, object]] = {}
    for row in branch_rows:
        branch = _mapping_or_issue(row, surface='branch_protection.item', issues=issues)
        if branch is None:
            continue
        name = _string_value(branch, 'name')
        if name:
            branches[name] = branch

    required_branches = (policy.canonical_integration_branch, *policy.release_branches)
    for branch_name in required_branches:
        branch = branches.get(branch_name)
        if branch is None:
            issues.append(
                f'branch_protection.{branch_name} missing from protected branches observation'
            )
            continue
        _validate_protected_branch(policy, branch_name, branch, issues)


def _validate_protected_branch(
    policy: GitLabRemoteObservationPolicy,
    branch_name: str,
    branch: Mapping[str, object],
    issues: list[str],
) -> None:
    if branch.get('allow_force_push') is not policy.remote_force_push_allowed:
        issues.append(
            f'branch_protection.{branch_name}.allow_force_push must be '
            f'{str(policy.remote_force_push_allowed).lower()}'
        )

    push_rows = _access_level_rows(branch.get('push_access_levels'))
    developer_levels = tuple(
        level
        for level in (_access_level(row) for row in push_rows)
        if level is not None and level <= policy.remote_developer_access_level_max
    )
    if developer_levels:
        issues.append(
            f'branch_protection.{branch_name}.push_access_levels must not allow ordinary '
            f'developer direct push, got access levels {_format_int_list(developer_levels)}'
        )

    maintainer_closeout_allowed = _maintainer_closeout_push_allowed(policy, branch_name)
    maintainer_push_present = any(
        _access_level(row) == policy.remote_maintainer_access_level for row in push_rows
    )
    if maintainer_closeout_allowed and not maintainer_push_present:
        issues.append(
            f'branch_protection.{branch_name}.push_access_levels must allow maintainer closeout '
            f'push at access level {policy.remote_maintainer_access_level}'
        )
    if not maintainer_closeout_allowed and maintainer_push_present:
        issues.append(
            f'branch_protection.{branch_name}.push_access_levels must not allow maintainer '
            'direct push'
        )

    merge_rows = _access_level_rows(branch.get('merge_access_levels'))
    if not any(_access_level(row) == policy.remote_maintainer_access_level for row in merge_rows):
        issues.append(
            f'branch_protection.{branch_name}.merge_access_levels must allow maintainer merge '
            f'at access level {policy.remote_maintainer_access_level}'
        )


def _validate_commit_signature_payload(
    policy: GitLabRemoteObservationPolicy,
    payload: object,
    issues: list[str],
) -> None:
    signature = _mapping_or_issue(payload, surface='commit_signature', issues=issues)
    if signature is None:
        return

    actual_status = _string_value(signature, 'verification_status')
    if actual_status != policy.project_commit_signature_status:
        issues.append(
            'commit_signature.verification_status must equal '
            f'{policy.project_commit_signature_status!r}, got '
            f'{actual_status or "<missing>"!r}'
        )

    actual_type = _string_value(signature, 'signature_type')
    if actual_type not in policy.project_accepted_signature_types:
        issues.append(
            'commit_signature.signature_type must be one of '
            f'{_format_code_list(policy.project_accepted_signature_types)}, got '
            f'{actual_type or "<missing>"!r}'
        )


def _maintainer_closeout_push_allowed(
    policy: GitLabRemoteObservationPolicy,
    branch_name: str,
) -> bool:
    if branch_name in policy.integration_branches:
        return policy.integration_maintainer_closeout_push_allowed
    if branch_name in policy.release_branches:
        return policy.release_maintainer_closeout_push_allowed
    return False


def _format_code_list(values: tuple[str, ...]) -> str:
    return ', '.join(f'`{value}`' for value in values)


def _format_int_list(values: tuple[int, ...]) -> str:
    return ', '.join(str(value) for value in values)
