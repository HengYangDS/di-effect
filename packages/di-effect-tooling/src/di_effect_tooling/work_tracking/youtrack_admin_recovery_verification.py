"""Verification and reporting helpers for local YouTrack admin recovery.

Responsibility: Verify credential or structural outcomes and build report-ready summaries.
Usage: Imported by `youtrack_admin_recovery` only.
Boundary: No repo filesystem access; operates on passed runtime state payloads.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_tooling.work_tracking.youtrack_hub_api import HubApi
from di_effect_tooling.work_tracking.youtrack_hub_api import HubRequestError
from di_effect_tooling.work_tracking.youtrack_hub_api import detail_identifier as _detail_identifier
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    extract_profile_email as _extract_profile_email,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _verify_identifier(
    *,
    client: HubApi,
    auth_module: Mapping[str, object],
    identifier: str,
    password: str,
) -> Dict[str, object]:
    """Verify one login or alias against the core auth module."""
    token = str(password or '')
    user_key = str(identifier or '').strip()
    if not token:
        return {
            'attempted': False,
            'ok': False,
            'identifier': user_key,
            'status': 'skipped',
            'message': 'password not provided',
        }
    try:
        detail = client.resolve_credentials(
            auth_module_id=str(auth_module.get('id', '') or '').strip(),
            username=user_key,
            password=token,
        )
    except (HubRequestError, RuntimeError, TypeError, ValueError) as exc:
        return {
            'attempted': True,
            'ok': False,
            'identifier': user_key,
            'status': 'error',
            'message': str(exc),
        }
    if isinstance(detail, dict) and detail:
        return {
            'attempted': True,
            'ok': True,
            'identifier': user_key,
            'status': 'authenticated',
            'detail_id': str(detail.get('id', '') or '').strip(),
            'resolved_login': str(detail.get('login', '') or '').strip(),
            'resolved_user_login': str(detail.get('user', {}).get('login', '') or '').strip()
            if isinstance(detail.get('user'), dict)
            else '',
        }
    return {
        'attempted': True,
        'ok': False,
        'identifier': user_key,
        'status': 'invalid-credentials',
        'message': 'credentials rejected',
    }


def _verify_retired_identifiers(
    *,
    client: HubApi,
    auth_module: Mapping[str, object],
    identifiers: List[str],
    password: str,
    enabled: bool,
) -> Dict[str, object]:
    """Verify that retired aliases no longer authenticate after apply."""
    deduped = _unique_non_empty(identifiers)
    if not enabled:
        return {
            'attempted': False,
            'ok': True,
            'checks': [],
            'message': 'retired alias verification skipped',
        }
    if not password:
        return {
            'attempted': False,
            'ok': True,
            'checks': [],
            'message': 'password not provided',
        }
    checks = [
        _verify_identifier(
            client=client,
            auth_module=auth_module,
            identifier=item,
            password=password,
        )
        for item in deduped
    ]
    ok = True
    for item in checks:
        status = str(item.get('status', '') or '')
        if status in {'authenticated', 'error'}:
            ok = False
    return {
        'attempted': True,
        'ok': ok,
        'checks': checks,
        'message': 'retired alias verification complete',
    }


def _build_structural_checks(
    *,
    state: Mapping[str, object],
    target_login: str,
    display_name: str,
    clear_profile_email: bool,
    prune_extra_details: bool,
) -> Dict[str, Dict[str, object]]:
    """Build structural state checks for the recovered runtime."""
    user = state.get('user')
    if not isinstance(user, dict):
        raise TypeError('state.user must be a JSON object')
    target_login_details = _coerce_dict_items(state.get('target_login_details'))
    extra_details = _coerce_dict_items(state.get('extra_details'))
    profile_email = _extract_profile_email(user)
    return {
        'user_login_matches': {
            'ok': str(user.get('login', '') or '').strip() == target_login,
            'expected': target_login,
            'actual': str(user.get('login', '') or '').strip(),
        },
        'user_name_matches': {
            'ok': str(user.get('name', '') or '').strip() == display_name,
            'expected': display_name,
            'actual': str(user.get('name', '') or '').strip(),
        },
        'target_login_detail_present': {
            'ok': len(target_login_details) >= 1,
            'expected': '>=1',
            'actual': len(target_login_details),
        },
        'target_login_detail_unique': {
            'ok': (len(target_login_details) == 1) if prune_extra_details else True,
            'expected': 1 if prune_extra_details else 'preserved',
            'actual': len(target_login_details),
        },
        'profile_email_cleared': {
            'ok': (not bool(profile_email)) if clear_profile_email else True,
            'expected': '' if clear_profile_email else 'preserved',
            'actual': profile_email,
        },
        'extra_details_pruned': {
            'ok': (len(extra_details) == 0) if prune_extra_details else True,
            'expected': 0 if prune_extra_details else 'preserved',
            'actual': len(extra_details),
            'identifiers': [_detail_identifier(item) for item in extra_details],
        },
    }


def _collect_verification_failures(
    *,
    post_password_check: Mapping[str, object],
    retired_identifier_checks: Mapping[str, object],
    structural_checks: Mapping[str, Mapping[str, object]],
    require_password_check: bool,
) -> List[str]:
    """Collect load-bearing verification failures for report and exit status."""
    failures: List[str] = []
    if (
        require_password_check
        and bool(post_password_check.get('attempted'))
        and not bool(post_password_check.get('ok'))
    ):
        failures.append(
            'target login {0} did not authenticate after recovery: {1}'.format(
                str(post_password_check.get('identifier', '') or ''),
                str(post_password_check.get('status', '') or ''),
            )
        )
    if bool(retired_identifier_checks.get('attempted')) and not bool(
        retired_identifier_checks.get('ok')
    ):
        for item in _coerce_dict_items(retired_identifier_checks.get('checks')):
            status = str(item.get('status', '') or '')
            if status == 'authenticated':
                failures.append(
                    'retired identifier still authenticates: {0}'.format(
                        str(item.get('identifier', '') or '')
                    )
                )
            elif status == 'error':
                failures.append(
                    'retired identifier verification failed: {0}'.format(
                        str(item.get('identifier', '') or '')
                    )
                )
    for key, value in structural_checks.items():
        if not bool(value.get('ok')):
            failures.append(
                'structural check failed: {0} expected={1} actual={2}'.format(
                    key,
                    value.get('expected'),
                    value.get('actual'),
                )
            )
    return failures


def _resolve_status(
    *,
    apply: bool,
    blockers: List[str],
    plan: List[Dict[str, object]],
    action_failures: List[Dict[str, object]],
    verification_failures: List[str],
) -> str:
    """Resolve one high-level status token for CLI exit and report summaries."""
    if blockers or action_failures:
        return 'blocked'
    if not apply:
        if plan or verification_failures:
            return 'changes-required'
        return 'ready'
    if verification_failures:
        return 'blocked'
    if plan:
        return 'applied'
    return 'noop'


def _summarize_state(state: Mapping[str, object]) -> Dict[str, object]:
    """Render one runtime state snapshot into report-safe summary fields."""
    user = state.get('user')
    auth_module = state.get('auth_module')
    if not isinstance(user, dict) or not isinstance(auth_module, dict):
        return {}
    details = _coerce_dict_items(state.get('details'))
    return {
        'user': {
            'id': str(user.get('id', '') or '').strip(),
            'login': str(user.get('login', '') or '').strip(),
            'name': str(user.get('name', '') or '').strip(),
            'profile_email': _extract_profile_email(user),
        },
        'auth_module': {
            'id': str(auth_module.get('id', '') or '').strip(),
            'name': str(auth_module.get('name', '') or '').strip(),
            'type': str(auth_module.get('type', '') or '').strip(),
        },
        'detail_count': len(details),
        'login_detail_count': len(_coerce_dict_items(state.get('login_details'))),
        'target_login_detail_count': len(_coerce_dict_items(state.get('target_login_details'))),
        'extra_detail_count': len(_coerce_dict_items(state.get('extra_details'))),
        'retired_identifiers': list(state.get('retired_identifiers', [])),
        'details': [
            {
                'id': str(item.get('id', '') or '').strip(),
                'type': str(item.get('type', '') or '').strip(),
                'identifier': _detail_identifier(item),
                'auth_module_id': str(item.get('authModule', {}).get('id', '') or '').strip()
                if isinstance(item.get('authModule'), dict)
                else '',
                'auth_module_name': str(item.get('authModule', {}).get('name', '') or '').strip()
                if isinstance(item.get('authModule'), dict)
                else '',
            }
            for item in details
        ],
    }


def _coerce_dict_items(raw: object) -> List[Dict[str, object]]:
    """Normalize one arbitrary collection payload to a list of JSON objects."""
    if not isinstance(raw, list):
        return []
    items: List[Dict[str, object]] = []
    for item in raw:
        if isinstance(item, dict):
            items.append(item)
    return items


def _unique_non_empty(values: List[str]) -> List[str]:
    """Return stable unique non-empty strings."""
    seen = set()
    ordered: List[str] = []
    for item in values:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return ordered


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
