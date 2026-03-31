"""State and planning helpers for local YouTrack admin recovery.

Responsibility: Resolve Hub user state and build or apply recovery plans.
Usage: Imported by `youtrack_admin_recovery` only.
Boundary: No repo filesystem access; operates on passed Hub clients and args.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_tooling.work_tracking.youtrack_hub_api import (
    CORE_AUTH_MODULE_TYPE as _CORE_AUTH_MODULE_TYPE,
)
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    EMAIL_DETAIL_TOKEN as _EMAIL_DETAIL_TOKEN,
)
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    LOGIN_DETAIL_TOKEN as _LOGIN_DETAIL_TOKEN,
)
from di_effect_tooling.work_tracking.youtrack_hub_api import HubApi
from di_effect_tooling.work_tracking.youtrack_hub_api import HubRequestError
from di_effect_tooling.work_tracking.youtrack_hub_api import detail_identifier as _detail_identifier
from di_effect_tooling.work_tracking.youtrack_hub_api import (
    detail_type_matches as _detail_type_matches,
)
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


def _resolve_runtime_state(
    *,
    client: HubApi,
    target_login: str,
    user_id: str,
) -> Dict[str, object]:
    """Discover the Hub user, auth module, and canonical/non-canonical details."""
    user = _resolve_user(client=client, target_login=target_login, user_id=user_id)
    details = _coerce_dict_items(user.get('details') if isinstance(user, dict) else [])
    login_details = [item for item in details if _detail_type_matches(item, _LOGIN_DETAIL_TOKEN)]
    email_details = [item for item in details if _detail_type_matches(item, _EMAIL_DETAIL_TOKEN)]
    target_login_details = [
        item for item in login_details if str(item.get('login', '') or '').strip() == target_login
    ]
    auth_module = _resolve_auth_module(
        client=client,
        login_details=login_details,
        target_login_details=target_login_details,
    )
    primary_target_detail_id = ''
    if target_login_details:
        primary_target_detail_id = str(target_login_details[0].get('id', '') or '').strip()
    extra_details = [
        item
        for item in details
        if (
            str(item.get('id', '') or '').strip() != primary_target_detail_id
            or not _detail_type_matches(item, _LOGIN_DETAIL_TOKEN)
            or _detail_identifier(item) != target_login
        )
        and (
            _detail_type_matches(item, _LOGIN_DETAIL_TOKEN)
            or _detail_type_matches(item, _EMAIL_DETAIL_TOKEN)
        )
    ]
    retired_identifiers = _unique_non_empty(
        [str(user.get('login', '') or '').strip()]
        + [_detail_identifier(item) for item in extra_details]
    )
    retired_identifiers = [
        item for item in retired_identifiers if item and str(item) != str(target_login)
    ]
    return {
        'user': user,
        'details': details,
        'login_details': login_details,
        'email_details': email_details,
        'target_login_details': target_login_details,
        'extra_details': extra_details,
        'auth_module': auth_module,
        'retired_identifiers': retired_identifiers,
    }


def _resolve_user(  # noqa: C901
    *, client: HubApi, target_login: str, user_id: str
) -> Dict[str, object]:
    """Resolve the canonical Hub user by explicit id, login search, or login-detail search."""
    explicit_user_id = str(user_id or '').strip()
    if explicit_user_id:
        return client.get_user(explicit_user_id)

    exact_users = [
        item
        for item in client.search_users('login:{0}'.format(target_login))
        if str(item.get('login', '') or '').strip() == target_login
    ]
    if len(exact_users) == 1:
        return client.get_user(str(exact_users[0].get('id') or '').strip())
    if len(exact_users) > 1:
        message = 'Multiple Hub users matched login:{0}'.format(target_login)
        raise RuntimeError(message)

    broad_users = client.search_users(target_login)
    filtered = []
    for item in broad_users:
        if str(item.get('login', '') or '').strip() == target_login:
            filtered.append(item)
            continue
        details = _coerce_dict_items(item.get('details') if isinstance(item, dict) else [])
        if target_login in [_detail_identifier(detail) for detail in details]:
            filtered.append(item)
    filtered_ids = _unique_non_empty([str(item.get('id', '') or '').strip() for item in filtered])
    if len(filtered_ids) == 1:
        return client.get_user(filtered_ids[0])
    if len(filtered_ids) > 1:
        message = 'Multiple Hub users matched target login or detail {0}'.format(target_login)
        raise RuntimeError(message)

    detail_hits = [
        item for item in client.list_user_details() if _detail_identifier(item) == target_login
    ]
    user_ids = _unique_non_empty(
        [
            str(item.get('user', {}).get('id', '') or '').strip()
            for item in detail_hits
            if isinstance(item.get('user'), dict)
        ]
    )
    if len(user_ids) == 1:
        return client.get_user(user_ids[0])
    if len(user_ids) > 1:
        message = 'Multiple Hub users own detail {0}'.format(target_login)
        raise RuntimeError(message)
    message = 'Unable to locate Hub user for target login {0}'.format(target_login)
    raise RuntimeError(message)


def _resolve_auth_module(
    *,
    client: HubApi,
    login_details: List[Dict[str, object]],
    target_login_details: List[Dict[str, object]],
) -> Dict[str, object]:
    """Resolve the core auth module used for local Hub password logins."""
    candidates = target_login_details or login_details
    modules = []
    for detail in candidates:
        auth_module = detail.get('authModule')
        if isinstance(auth_module, dict) and str(auth_module.get('id', '') or '').strip():
            modules.append(auth_module)
    module_ids = _unique_non_empty([str(item.get('id', '') or '').strip() for item in modules])
    if len(module_ids) == 1:
        return dict(modules[0])

    auth_modules = client.list_auth_modules()
    active = [item for item in auth_modules if not bool(item.get('disabled'))]
    hub_named = [
        item for item in active if str(item.get('name', '') or '').strip().lower() == 'hub'
    ]
    if hub_named:
        return dict(hub_named[0])
    core_modules = [
        item
        for item in active
        if _CORE_AUTH_MODULE_TYPE in str(item.get('type', '') or '').strip().lower()
    ]
    if core_modules:
        return dict(core_modules[0])
    if len(active) == 1:
        return dict(active[0])
    raise RuntimeError('Unable to resolve one core Hub auth module for admin recovery')


def _build_plan(  # noqa: C901
    *,
    state: Mapping[str, object],
    target_login: str,
    display_name: str,
    clear_profile_email: bool,
    prune_extra_details: bool,
    password_source: str,
    password_env_name: str,
    password_check: Mapping[str, object],
    default_password_env: str,
    source_none: str,
) -> Tuple[List[Dict[str, object]], List[str], Dict[str, object]]:
    """Build one mutation plan and report blockers before any apply step."""
    user = state.get('user')
    if not isinstance(user, dict):
        raise TypeError('state.user must be a JSON object')
    target_login_details = _coerce_dict_items(state.get('target_login_details'))
    extra_details = _coerce_dict_items(state.get('extra_details'))
    auth_module = state.get('auth_module')
    if not isinstance(auth_module, dict):
        raise TypeError('state.auth_module must be a JSON object')

    needs_identity_update = (
        str(user.get('login', '') or '').strip() != target_login
        or str(user.get('name', '') or '').strip() != display_name
    )
    needs_profile_email_clear = bool(clear_profile_email and _extract_profile_email(user))
    target_login_detail_missing = len(target_login_details) == 0
    password_check_attempted = bool(password_check.get('attempted'))
    password_check_failed = bool(password_check_attempted and not password_check.get('ok'))
    password_check_error = str(password_check.get('status', '') or '') == 'error'
    password_reset_required = bool(target_login_details and password_check_failed)
    credential_provided = password_source != source_none
    blockers: List[str] = []
    if password_check_error:
        blockers.append(
            'target login verification failed before planning: {0}'.format(
                str(password_check.get('message', '') or '')
            )
        )
    if target_login_detail_missing and not credential_provided:
        blockers.append(
            'target login detail is missing; provide --password or set {0}'.format(
                password_env_name or default_password_env
            )
        )

    actions: List[Dict[str, object]] = []
    if needs_identity_update:
        actions.append(
            {
                'phase': 'identity',
                'action': 'normalize-user-identity',
                'login': target_login,
                'display_name': display_name,
                'reason': 'user login or display name differs from the canonical target',
            }
        )
    if needs_profile_email_clear:
        actions.append(
            {
                'phase': 'profile',
                'action': 'clear-profile-email',
                'reason': 'profile email should be empty for canonical local admin login',
            }
        )

    target_detail_ids = {
        str(item.get('id', '') or '').strip() for item in target_login_details if item.get('id')
    }
    if prune_extra_details and not (target_login_detail_missing or password_reset_required):
        actions.extend(_build_delete_detail_actions(extra_details, phase='cleanup'))

    if password_reset_required:
        actions.extend(_build_delete_detail_actions(target_login_details, phase='target-reset'))

    if target_login_detail_missing or password_reset_required:
        actions.append(
            {
                'phase': 'create-target',
                'action': 'create-login-detail',
                'login': target_login,
                'auth_module_id': str(auth_module.get('id', '') or '').strip(),
                'reason': 'canonical login detail is missing or the supplied password is not valid',
            }
        )

    if prune_extra_details and (target_login_detail_missing or password_reset_required):
        deferred_details = []
        for item in extra_details:
            detail_id = str(item.get('id', '') or '').strip()
            if password_reset_required and detail_id in target_detail_ids:
                continue
            deferred_details.append(item)
        actions.extend(_build_delete_detail_actions(deferred_details, phase='cleanup-after-create'))

    analysis = {
        'identity_update_needed': needs_identity_update,
        'profile_email_clear_needed': needs_profile_email_clear,
        'target_login_detail_missing': target_login_detail_missing,
        'password_check_attempted': password_check_attempted,
        'target_password_invalid': password_check_failed,
        'password_reset_required': password_reset_required,
        'extra_detail_count': len(extra_details),
        'retired_identifiers_to_verify': list(state.get('retired_identifiers', []))
        if prune_extra_details
        else [],
    }
    return actions, blockers, analysis


def _build_delete_detail_actions(
    details: List[Dict[str, object]],
    *,
    phase: str,
) -> List[Dict[str, object]]:
    """Render delete actions for one detail list."""
    actions: List[Dict[str, object]] = []
    for detail in details:
        actions.append(
            {
                'phase': phase,
                'action': 'delete-user-detail',
                'detail_id': str(detail.get('id', '') or '').strip(),
                'detail_type': str(detail.get('type', '') or '').strip(),
                'identifier': _detail_identifier(detail),
                'reason': 'remove non-canonical login/email detail',
            }
        )
    return actions


def _preview_plan(
    *,
    plan: List[Dict[str, object]],
    status: str,
    message: str,
) -> List[Dict[str, object]]:
    """Render one plan as non-mutating preview action results."""
    return [{**item, 'status': status, 'message': message} for item in plan]


def _apply_plan(  # noqa: C901
    *,
    client: HubApi,
    state: Mapping[str, object],
    plan: List[Dict[str, object]],
    password: str,
) -> List[Dict[str, object]]:
    """Apply one plan sequentially, stopping after the first mutation failure."""
    user = state.get('user')
    auth_module = state.get('auth_module')
    if not isinstance(user, dict) or not isinstance(auth_module, dict):
        raise TypeError('state.user and state.auth_module must be JSON objects')
    user_id = str(user.get('id', '') or '').strip()
    auth_module_id = str(auth_module.get('id', '') or '').strip()
    if not user_id:
        raise RuntimeError('state.user.id is required for apply')
    if not auth_module_id:
        raise RuntimeError('state.auth_module.id is required for apply')

    failed = False
    results: List[Dict[str, object]] = []
    for item in plan:
        action = str(item.get('action', '') or '')
        result = dict(item)
        if failed:
            result['status'] = 'skipped'
            result['message'] = 'blocked by previous failure'
            results.append(result)
            continue
        try:
            if action == 'normalize-user-identity':
                client.update_user(
                    user_id=user_id,
                    body={
                        'login': str(item.get('login', '') or '').strip(),
                        'name': str(item.get('display_name', '') or '').strip(),
                    },
                )
            elif action == 'clear-profile-email':
                client.update_user(
                    user_id=user_id,
                    body={
                        'profile': {
                            'email': {
                                'email': None,
                                'verified': False,
                            }
                        }
                    },
                )
            elif action == 'delete-user-detail':
                client.delete_user_detail(
                    user_id=user_id,
                    detail_id=str(item.get('detail_id', '') or '').strip(),
                )
            elif action == 'create-login-detail':
                if not password:
                    raise RuntimeError('target password is required to create the canonical login')
                client.create_login_detail(
                    user_id=user_id,
                    auth_module_id=auth_module_id,
                    login=str(item.get('login', '') or '').strip(),
                    password=password,
                )
            else:
                message = 'unsupported plan action {0}'.format(action)
                raise RuntimeError(message)
            result['status'] = 'ok'
            result['message'] = 'applied'
        except (HubRequestError, RuntimeError, TypeError, ValueError) as exc:
            result['status'] = 'failed'
            result['message'] = str(exc)
            failed = True
        results.append(result)
    return results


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
