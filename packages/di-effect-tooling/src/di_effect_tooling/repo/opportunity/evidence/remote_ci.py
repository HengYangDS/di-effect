"""Remote CI skill evidence parsing.

Responsibility: parse bounded remote CI runtime observations for skill evidence.
Usage: called by skill opportunity evidence mining.
Boundary: structured JSONL parsing only; no provider API calls or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document

# ============================================================================
# Types and Constants
# ============================================================================

CI_RUNTIME_PARITY_SKILL = 'di-effect-ci-runtime-parity-diagnosis'
REMOTE_CI_PIPELINE_EVIDENCE_PATHS = frozenset(('var/evidence/ci/remote-pipelines.events.jsonl',))
_REMOTE_CI_PIPELINE_EVENTS = frozenset(
    (
        'remote_ci_pipeline',
        'remote_ci_pipeline_observation',
        'remote_ci_job',
        'remote_ci_job_observation',
        'remote_pipeline_observation',
        'gitlab_pipeline',
        'gitlab_job',
        'github_workflow_run',
    )
)
_REMOTE_CI_PIPELINE_STATUS_EVENTS = frozenset(
    (
        'remote_ci_pipeline',
        'remote_ci_pipeline_observation',
        'remote_pipeline_observation',
        'gitlab_pipeline',
        'github_workflow_run',
    )
)
_REMOTE_CI_PROVIDERS = frozenset(('gitlab', 'github'))
_REMOTE_CI_STUCK_STATUSES = frozenset(('created', 'waiting_for_resource'))
_REMOTE_CI_STUCK_STATUS_MIN_SECONDS = 300.0
_REMOTE_CI_MIN_SHA_MATCH_LENGTH = 7
_REMOTE_CI_OBSERVED_AT_KEYS = ('observed_at', 'checked_at', 'detected_at')
_REMOTE_CI_SCHEDULER_RESIDUAL_BOOL_KEYS = frozenset(
    (
        'scheduler_residual',
        'manual_retry_required',
        'retry_required',
        'retry_attempted',
        'job_assignment_stalled',
        'job_assignment_residual',
        'runner_assignment_missing',
    )
)
_REMOTE_CI_RUNTIME_RESIDUAL_BOOL_KEYS = frozenset(
    (
        'runtime_residual',
        'dependency_residual',
        'dependency_fetch_residual',
        'external_dependency_residual',
        'network_residual',
    )
)
_REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES = frozenset(
    (
        'apt_fetch',
        'dependency_fetch',
        'external_dependency',
        'mcp_smoke_timeout',
        'network_timeout',
        'package_fetch',
        'package_install',
        'pypi_timeout',
        'runner_resource_pressure',
    )
)
_REMOTE_CI_SUCCESS_STATUSES = frozenset(('passed', 'success', 'succeeded'))
_RemoteCiResidual = tuple[str, str, Mapping[object, object]]

# ============================================================================
# Public API
# ============================================================================


def is_remote_ci_pipeline_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is the remote CI evidence JSONL file."""
    return rel_source in REMOTE_CI_PIPELINE_EVIDENCE_PATHS


def remote_ci_unresolved_runtime_residual_detail(text: str) -> str | None:
    """Return source detail when no later parseable remote CI row clears the residual."""
    if not text:
        return None
    rows: list[Mapping[object, object]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            payload = parse_json_document(line)
        except ValueError:
            continue
        if not isinstance(payload, Mapping):
            continue
        rows.append(cast('Mapping[object, object]', payload))
    return remote_ci_unresolved_runtime_residual_detail_from_rows(
        cast('Sequence[Mapping[str, object]]', rows)
    )


def remote_ci_unresolved_runtime_residual_detail_from_rows(
    rows: Sequence[Mapping[str, object]],
) -> str | None:
    """Return source detail from pre-parsed remote CI JSONL rows."""
    unresolved_runtime_residual: _RemoteCiResidual | None = None
    for row in rows:
        unresolved_runtime_residual = _remote_ci_row_residual(
            cast('Mapping[object, object]', row),
            prior_residual=unresolved_runtime_residual,
        )
    if unresolved_runtime_residual is None:
        return None
    return _remote_ci_residual_detail_text(unresolved_runtime_residual)


def remote_ci_public_ref_success_gap_detail_from_rows(
    rows: Sequence[Mapping[str, object]],
    *,
    expected_ref_shas: Mapping[str, str],
) -> str | None:
    """Return detail when retained evidence lacks success for current public refs."""
    expected = _normalized_expected_ref_shas(expected_ref_shas)
    if not expected:
        return None
    success_refs: set[str] = set()
    observed_statuses: dict[str, str] = {}
    for row in rows:
        payload = cast('Mapping[object, object]', row)
        if not _is_remote_ci_pipeline_status_payload(payload):
            continue
        ref = _payload_token(payload, 'ref')
        expected_sha = expected.get(ref)
        if not expected_sha:
            continue
        sha = _payload_token(payload, 'sha')
        if not _remote_ci_shas_compatible(sha, expected_sha):
            continue
        status = _remote_ci_status(payload)
        recovered_status = _remote_ci_recovered_status(payload)
        observed_statuses[ref] = recovered_status or status or 'observed_without_status'
        if status in _REMOTE_CI_SUCCESS_STATUSES or recovered_status in _REMOTE_CI_SUCCESS_STATUSES:
            success_refs.add(ref)
    missing_refs = [ref for ref in sorted(expected) if ref not in success_refs]
    if not missing_refs:
        return None
    return _remote_ci_public_ref_success_gap_detail(
        missing_refs,
        expected_ref_shas=expected,
        observed_statuses=observed_statuses,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _remote_ci_row_residual(
    payload: Mapping[object, object],
    *,
    prior_residual: _RemoteCiResidual | None,
) -> _RemoteCiResidual | None:
    """Return the updated unresolved residual after one row."""
    if not _is_remote_ci_pipeline_payload(payload):
        return prior_residual
    if _has_remote_ci_runtime_residual(payload):
        if _remote_ci_recovery_closes_residual(payload):
            return _prior_after_self_closed_residual(payload, prior_residual=prior_residual)
        return 'runtime', _remote_ci_residual_detail(payload, kind='runtime'), payload
    if _has_remote_ci_scheduler_residual(payload):
        if _remote_ci_recovery_closes_residual(payload):
            return _prior_after_self_closed_residual(payload, prior_residual=prior_residual)
        return 'scheduler', _remote_ci_residual_detail(payload, kind='scheduler'), payload
    if _remote_ci_clean_observation_closes_residual(payload, prior_residual=prior_residual):
        return None
    return prior_residual


def _prior_after_self_closed_residual(
    payload: Mapping[object, object],
    *,
    prior_residual: _RemoteCiResidual | None,
) -> _RemoteCiResidual | None:
    if prior_residual is None:
        return None
    if _remote_ci_observation_matches_residual(payload, prior_residual):
        return None
    return prior_residual


def _remote_ci_clean_observation_closes_residual(
    payload: Mapping[object, object],
    *,
    prior_residual: _RemoteCiResidual | None,
) -> bool:
    if prior_residual is None:
        return False
    if not _remote_ci_observation_matches_residual(payload, prior_residual):
        return False
    return (
        _remote_ci_status(payload) in _REMOTE_CI_SUCCESS_STATUSES
        or _remote_ci_recovered_status(payload) in _REMOTE_CI_SUCCESS_STATUSES
    )


def _remote_ci_observation_matches_residual(
    payload: Mapping[object, object],
    residual: _RemoteCiResidual,
) -> bool:
    residual_payload = _remote_ci_residual_payload(residual)
    if not _remote_ci_providers_compatible(payload, residual_payload):
        return False
    for key in ('job_id', 'pipeline_id', 'run_id', 'workflow_run_id'):
        if _payload_tokens_match(payload, residual_payload, key):
            return True
    if _remote_ci_sha_ref_matches(payload, residual_payload):
        return True
    return _remote_ci_residual_kind(residual) == 'scheduler' and _payload_tokens_match(
        payload,
        residual_payload,
        'ref',
    )


def _remote_ci_residual_kind(residual: _RemoteCiResidual) -> str:
    return residual[0]


def _remote_ci_residual_detail_text(residual: _RemoteCiResidual) -> str:
    return residual[1]


def _remote_ci_residual_payload(residual: _RemoteCiResidual) -> Mapping[object, object]:
    return residual[2]


def _remote_ci_providers_compatible(
    payload: Mapping[object, object],
    residual_payload: Mapping[object, object],
) -> bool:
    provider = _payload_token(payload, 'provider')
    residual_provider = _payload_token(residual_payload, 'provider')
    return not (provider and residual_provider and provider != residual_provider)


def _payload_tokens_match(
    payload: Mapping[object, object],
    residual_payload: Mapping[object, object],
    key: str,
) -> bool:
    token = _payload_token(payload, key)
    residual_token = _payload_token(residual_payload, key)
    return bool(token and residual_token and token == residual_token)


def _remote_ci_sha_ref_matches(
    payload: Mapping[object, object],
    residual_payload: Mapping[object, object],
) -> bool:
    sha = _payload_token(payload, 'sha')
    residual_sha = _payload_token(residual_payload, 'sha')
    if not sha or not residual_sha or sha != residual_sha:
        return False
    ref = _payload_token(payload, 'ref')
    residual_ref = _payload_token(residual_payload, 'ref')
    return not (ref and residual_ref and ref != residual_ref)


def _is_remote_ci_pipeline_payload(payload: Mapping[object, object]) -> bool:
    event = _lowered_payload_text(payload, 'event')
    provider = _lowered_payload_text(payload, 'provider')
    if event in _REMOTE_CI_PIPELINE_EVENTS:
        return True
    return provider in _REMOTE_CI_PROVIDERS and any(
        key in payload for key in ('pipeline_id', 'run_id', 'workflow_run_id', 'job_id')
    )


def _is_remote_ci_pipeline_status_payload(payload: Mapping[object, object]) -> bool:
    event = _lowered_payload_text(payload, 'event')
    if event in _REMOTE_CI_PIPELINE_STATUS_EVENTS:
        return True
    if 'job_id' in payload:
        return False
    provider = _lowered_payload_text(payload, 'provider')
    return provider in _REMOTE_CI_PROVIDERS and any(
        key in payload for key in ('pipeline_id', 'run_id', 'workflow_run_id')
    )


def _has_remote_ci_scheduler_residual(payload: Mapping[object, object]) -> bool:
    if any(_payload_bool(payload, key) for key in _REMOTE_CI_SCHEDULER_RESIDUAL_BOOL_KEYS):
        return True
    status = _remote_ci_status(payload)
    if status not in _REMOTE_CI_STUCK_STATUSES:
        return False
    if any(_payload_bool(payload, key) for key in ('stuck', 'stalled')):
        return True
    return _remote_ci_stuck_age_seconds(payload) >= _REMOTE_CI_STUCK_STATUS_MIN_SECONDS


def _has_remote_ci_runtime_residual(payload: Mapping[object, object]) -> bool:
    if _remote_ci_status(payload) not in {'failed', 'failure'}:
        return False
    if any(_payload_bool(payload, key) for key in _REMOTE_CI_RUNTIME_RESIDUAL_BOOL_KEYS):
        return True
    category = _lowered_payload_text(payload, 'failure_category')
    if category in _REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES:
        return True
    issue = _lowered_payload_text(payload, 'issue')
    return issue in _REMOTE_CI_RUNTIME_RESIDUAL_CATEGORIES


def _remote_ci_residual_detail(payload: Mapping[object, object], *, kind: str) -> str:
    detail_parts = []
    for label, key in (
        ('provider', 'provider'),
        ('pipeline_id', 'pipeline_id'),
        ('job_id', 'job_id'),
        ('job_name', 'job_name'),
        ('stage', 'stage'),
        ('run_id', 'run_id'),
        ('ref', 'ref'),
        ('status', 'status'),
        ('pipeline_status', 'pipeline_status'),
        ('failure_category', 'failure_category'),
        ('dependency_source', 'dependency_source'),
        ('failure_pattern', 'failure_pattern'),
        ('manual_retry_required', 'manual_retry_required'),
        ('retry_required', 'retry_required'),
        ('retry_attempted', 'retry_attempted'),
        ('job_assignment_stalled', 'job_assignment_stalled'),
        ('job_assignment_residual', 'job_assignment_residual'),
        ('runner_assignment_missing', 'runner_assignment_missing'),
        ('job_count', 'job_count'),
        ('created_job_count', 'created_job_count'),
        ('null_runner_job_count', 'null_runner_job_count'),
        ('null_queued_duration_job_count', 'null_queued_duration_job_count'),
        ('tag_count', 'tag_count'),
        ('tag_list', 'tag_list'),
        ('tags_missing', 'tags_missing'),
        ('resource_group', 'resource_group'),
        ('resource_group_missing', 'resource_group_missing'),
        ('runner_id', 'runner_id'),
        ('runner_status', 'runner_status'),
        ('runner_online', 'runner_online'),
        ('runner_idle', 'runner_idle'),
        ('emulator_proof', 'emulator_proof'),
        ('emulator_status', 'emulator_status'),
        ('stuck_seconds', 'stuck_seconds'),
        ('age_seconds', 'age_seconds'),
        ('recovery_action', 'recovery_action'),
        ('recovered_status', 'recovered_status'),
    ):
        value = payload.get(key)
        if value is None or str(value).strip() == '':
            continue
        detail_parts.append(f'{label}={value}')
    detail_parts.extend(_remote_ci_derived_residual_details(payload))
    if not any(key in payload for key in ('age_seconds', 'stuck_seconds')):
        derived_age_seconds = _remote_ci_derived_age_seconds(payload)
        if derived_age_seconds > 0:
            detail_parts.append(f'age_seconds={_format_seconds(derived_age_seconds)}')
    sha = str(payload.get('sha') or '').strip()
    if sha:
        detail_parts.append(f'sha={sha[:12]}')
    log_excerpt = str(payload.get('log_excerpt') or '').strip()
    if log_excerpt:
        detail_parts.append(f'log_excerpt={_compact_detail(log_excerpt)}')
    if not detail_parts:
        return f'remote_ci_{kind}_residual'
    return 'remote_ci_{}_residual: {}'.format(kind, '; '.join(detail_parts))


def _remote_ci_recovery_closes_residual(payload: Mapping[object, object]) -> bool:
    """Return whether one row records successful recovery for its own residual."""
    if not _has_recovery_action(payload):
        return False
    return _remote_ci_recovered_status(payload) in {'passed', 'success', 'succeeded'}


def _has_recovery_action(payload: Mapping[object, object]) -> bool:
    return bool(str(payload.get('recovery_action') or '').strip())


def _remote_ci_recovered_status(payload: Mapping[object, object]) -> str:
    return _lowered_payload_text(payload, 'recovered_status')


def _normalized_expected_ref_shas(expected_ref_shas: Mapping[str, str]) -> dict[str, str]:
    return {
        str(ref).strip().lower(): str(sha).strip().lower()
        for ref, sha in expected_ref_shas.items()
        if str(ref).strip() and str(sha).strip()
    }


def _remote_ci_shas_compatible(observed_sha: str, expected_sha: str) -> bool:
    if not observed_sha or not expected_sha:
        return False
    if observed_sha == expected_sha:
        return True
    shortest = min(len(observed_sha), len(expected_sha))
    if shortest < _REMOTE_CI_MIN_SHA_MATCH_LENGTH:
        return False
    return observed_sha.startswith(expected_sha) or expected_sha.startswith(observed_sha)


def _remote_ci_public_ref_success_gap_detail(
    missing_refs: Sequence[str],
    *,
    expected_ref_shas: Mapping[str, str],
    observed_statuses: Mapping[str, str],
) -> str:
    parts = []
    for ref in missing_refs:
        sha = expected_ref_shas[ref]
        status = observed_statuses.get(ref)
        if status:
            parts.append(f'{ref}@{sha[:12]} status={status}')
        else:
            parts.append(f'{ref}@{sha[:12]} no_success_observation')
    return 'remote_ci_public_ref_success_missing: {}'.format('; '.join(parts))


def _remote_ci_derived_residual_details(payload: Mapping[object, object]) -> list[str]:
    details: list[str] = []
    if not _looks_like_unassigned_gitlab_created_residual(payload):
        return details
    details.append('classification=gitlab_scheduler_assignment_residual')
    if _remote_ci_emulator_proved_repo_script(payload):
        details.append('repo_script_status=emulator_proven')
    if _remote_ci_runner_ready(payload):
        details.append('runner_status=runner_ready')
    if not _has_recovery_action(payload):
        details.append('recommended_action=cancel-and-retry')
    return details


def _looks_like_unassigned_gitlab_created_residual(payload: Mapping[object, object]) -> bool:
    if _lowered_payload_text(payload, 'provider') != 'gitlab':
        return False
    if _remote_ci_status(payload) != 'created':
        return False
    if not (
        _payload_bool(payload, 'job_assignment_stalled')
        or _payload_bool(payload, 'job_assignment_residual')
        or _remote_ci_stuck_age_seconds(payload) >= _REMOTE_CI_STUCK_STATUS_MIN_SECONDS
    ):
        return False
    return (
        _payload_bool(payload, 'runner_assignment_missing')
        or _payload_float(
            payload,
            'null_runner_job_count',
        )
        > 0
    )


def _remote_ci_emulator_proved_repo_script(payload: Mapping[object, object]) -> bool:
    emulator_status = _lowered_payload_text(payload, 'emulator_status')
    return emulator_status in {'passed', 'success', 'succeeded'} and bool(
        str(payload.get('emulator_proof') or '').strip()
    )


def _remote_ci_runner_ready(payload: Mapping[object, object]) -> bool:
    runner_status = _lowered_payload_text(payload, 'runner_status')
    return _payload_bool(payload, 'runner_online') or runner_status in {
        'active',
        'online',
        'ready',
        'running',
    }


def _remote_ci_status(payload: Mapping[object, object]) -> str:
    return _lowered_payload_text(payload, 'status') or _lowered_payload_text(
        payload,
        'pipeline_status',
    )


def _lowered_payload_text(payload: Mapping[object, object], key: str) -> str:
    return str(payload.get(key) or '').strip().lower()


def _payload_token(payload: Mapping[object, object], key: str) -> str:
    return str(payload.get(key) or '').strip().lower()


def _payload_bool(payload: Mapping[object, object], key: str) -> bool:
    value = payload.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'yes', 'y'}
    return False


def _payload_float(payload: Mapping[object, object], key: str) -> float:
    value = payload.get(key)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return 0.0
    return 0.0


def _remote_ci_stuck_age_seconds(payload: Mapping[object, object]) -> float:
    return max(
        _payload_float(payload, 'age_seconds'),
        _payload_float(payload, 'stuck_seconds'),
        _remote_ci_derived_age_seconds(payload),
    )


def _remote_ci_derived_age_seconds(payload: Mapping[object, object]) -> float:
    created_at = _payload_datetime(payload, 'created_at')
    observed_at = _payload_observed_datetime(payload)
    if created_at is None or observed_at is None:
        return 0.0
    return max((observed_at - created_at).total_seconds(), 0.0)


def _payload_observed_datetime(payload: Mapping[object, object]) -> datetime | None:
    for key in _REMOTE_CI_OBSERVED_AT_KEYS:
        value = _payload_datetime(payload, key)
        if value is not None:
            return value
    return None


def _payload_datetime(payload: Mapping[object, object], key: str) -> datetime | None:
    value = str(payload.get(key) or '').strip()
    if not value:
        return None
    if value.endswith('Z'):
        value = f'{value[:-1]}+00:00'
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _format_seconds(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f'{value:.3f}'.rstrip('0').rstrip('.')


def _compact_detail(value: str, *, limit: int = 120) -> str:
    text = ' '.join(str(value).split())
    if len(text) <= limit:
        return text
    return f'{text[: limit - 3]}...'
