#!/usr/bin/env python
"""Validate single-master work-tracking control-plane lock semantics.

Exit codes:
  0: policy/runtime lock contract is valid
  1: lock contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status

# ============================================================================
# Helpers
# ============================================================================


def _collect_status_by_provider() -> Dict[str, Dict[str, object]]:
    """Collect control-plane lock status for each allowed provider."""
    statuses: Dict[str, Dict[str, object]] = {}
    for provider in WORK_TRACKING_ALLOWED_PROVIDERS:
        payload = resolve_control_plane_lock_status(
            provider,
            allow_adapter_mode=False,
            enforce_single_master=True,
            environ={},
        )
        statuses[provider] = payload
    return statuses


def _collect_issues() -> Tuple[List[str], Dict[str, Dict[str, object]]]:
    """Collect lock-contract issues and supporting provider statuses."""
    issues: List[str] = []
    statuses = _collect_status_by_provider()
    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    master = single_master_provider()
    default_provider = str(WORK_TRACKING_DEFAULT_PROVIDER)

    if master not in allowed:
        issues.append(
            'single master provider is not in allowed providers: '
            f'master={master} allowed={",".join(allowed)}'
        )
    if default_provider != master:
        issues.append(
            'default provider must equal single master provider: '
            f'default={default_provider} master={master}'
        )
    if is_adapter_only_provider(master):
        issues.append(f'single master provider must not be adapter-only: {master}')

    for provider in allowed:
        payload = statuses.get(provider, {})
        violations = payload.get('violations')
        if not isinstance(violations, list):
            violations = []
        authoritative = bool(payload.get('authoritative_provider'))
        locked = bool(payload.get('control_plane_locked'))
        adapter_only = bool(payload.get('adapter_only'))

        if provider == master:
            if not authoritative:
                issues.append(f'master provider must be authoritative: {provider}')
            if not locked:
                issues.append(f'master provider must be control-plane locked: {provider}')
            if violations:
                issues.append(
                    'master provider must not emit lock violations: '
                    f'{provider} -> {"; ".join(str(item) for item in violations)}'
                )
            continue

        if authoritative:
            issues.append(f'non-master provider must not be authoritative: {provider}')
        if locked:
            issues.append(f'non-master provider must not be control-plane locked: {provider}')
        if not violations:
            issues.append(f'non-master provider must emit lock violations: {provider}')
            continue
        if adapter_only:
            if not any('adapter-only' in str(item) for item in violations):
                issues.append(
                    'adapter-only provider violations must include adapter-only marker: '
                    f'{provider} -> {"; ".join(str(item) for item in violations)}'
                )
        elif not any('single-master authority' in str(item) for item in violations):
            issues.append(
                'non-master provider violations must include single-master marker: '
                f'{provider} -> {"; ".join(str(item) for item in violations)}'
            )

    return issues, statuses


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    issues, statuses = _collect_issues()
    if issues:
        emit_line('Work-tracking control-plane lock check failed:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line('Provider statuses:')
        for provider in sorted(statuses):
            payload = statuses[provider]
            emit_line(
                '- {0}: authoritative={1} locked={2} adapter_only={3} violations={4}'.format(
                    provider,
                    bool(payload.get('authoritative_provider')),
                    bool(payload.get('control_plane_locked')),
                    bool(payload.get('adapter_only')),
                    len(payload.get('violations') or []),
                )
            )
        return 1
    emit_line('Work-tracking control-plane lock check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
