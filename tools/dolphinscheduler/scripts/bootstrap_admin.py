"""Bootstrap DolphinScheduler admin credentials from environment variables.

Best-effort helper for local/demo stacks. Uses the REST API and retries until the service is
available.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import time
from typing import Dict
from typing import Optional
from typing import Tuple
from urllib import error
from urllib import parse
from urllib import request

from di_effect_cli.output import emit_line
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import require_env

# ============================================================================
# Helpers
# ============================================================================


def _normalize_base_url(raw: str) -> str:
    """Normalize base url.

    Args:
        raw (str): Base URL string.

    Returns:
        str: Normalized base URL.
    """
    url = raw.rstrip('/')
    if not url.endswith('/dolphinscheduler'):
        url = f'{url}/dolphinscheduler'
    return url


def _post_form(
    url: str, payload: Dict[str, object], headers: Optional[Dict[str, str]] = None
) -> Dict[str, object]:
    """Return post form.

    Args:
        url (str): Endpoint URL.
        payload (Dict[str, object]): Form payload.
        headers (Optional[Dict[str, str]]): Optional headers.

    Returns:
        Dict[str, object]: Parsed JSON response or raw payload.
    """
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {})
    try:
        with request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode('utf-8')
    except error.HTTPError as exc:
        body_bytes = exc.read() if hasattr(exc, 'read') else None
        body = body_bytes.decode('utf-8') if body_bytes else str(exc)
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _get_json(url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, object]:
    """Return JSON.

    Args:
        url (str): Endpoint URL.
        headers (Optional[Dict[str, str]]): Optional headers.

    Returns:
        Dict[str, object]: Parsed JSON response or raw payload.
    """
    req = request.Request(url, headers=headers or {})
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _is_success(payload: Dict[str, object]) -> bool:
    """Return whether success.

    Args:
        payload (Dict[str, object]): Response payload.

    Returns:
        bool: Whether the response indicates success.
    """
    if payload.get('success') is True:
        return True
    return payload.get('code') == 0


def _extract_token(payload: Dict[str, object]) -> Optional[str]:
    """Return extract token.

    Args:
        payload (Dict[str, object]): Response payload.

    Returns:
        Optional[str]: Session token when available.
    """
    data = payload.get('data') if isinstance(payload.get('data'), dict) else {}
    for key in ('token', 'sessionId', 'session_id', 'session'):
        value = data.get(key)
        if value:
            return str(value)
    return None


def _extract_user_id(payload: Dict[str, object]) -> Optional[int]:
    """Return extract user ID.

    Args:
        payload (Dict[str, object]): Response payload.

    Returns:
        Optional[int]: User id when available.
    """
    data = payload.get('data') if isinstance(payload.get('data'), dict) else {}
    for key in ('userId', 'user_id', 'id'):
        value = data.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _try_login(
    base_url: str, username: str, password: str
) -> Tuple[Optional[str], Optional[int], Dict[str, object]]:
    """Return try login.

    Args:
        base_url (str): DolphinScheduler base URL.
        username (str): Username.
        password (str): Password.

    Returns:
        Tuple[Optional[str], Optional[int], Dict[str, object]]: Token, user id, response.
    """
    payload = {'userName': username, 'userPassword': password}
    response = _post_form(f'{base_url}/login', payload)
    if not _is_success(response):
        return None, None, response
    return _extract_token(response), _extract_user_id(response), response


def _update_password(  # noqa: PLR0913 - explicit API params
    base_url: str,
    *,
    token_header: str,
    token: str,
    username: str,
    new_password: str,
    admin_id: int,
    tenant_id: int,
    email: str,
    phone: str,
    user_type: str,
    state: int,
    queue: str,
    time_zone: str,
) -> Dict[str, object]:
    """Return update password.

    Args:
        base_url (str): DolphinScheduler base URL.
        token_header (str): Token header name.
        token (str): Session token.
        username (str): Username.
        new_password (str): New password.
        admin_id (int): Admin user id.
        tenant_id (int): Tenant id.
        email (str): Admin email.
        phone (str): Admin phone.
        user_type (str): User type.
        state (int): User state.
        queue (str): Queue name.
        time_zone (str): Time zone.

    Returns:
        Dict[str, object]: Response payload.
    """
    headers = {token_header: token}
    payload = {
        'id': admin_id,
        'userName': username,
        'userPassword': new_password,
        'tenantId': tenant_id,
        'email': email,
        'phone': phone,
        'userType': user_type,
        'state': state,
        'queue': queue,
        'timeZone': time_zone,
    }
    return _post_form(f'{base_url}/users/update', payload, headers=headers)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Bootstrap the DolphinScheduler admin password.

    Returns:
        int: Exit code.

    Raises:
        RuntimeError: If login or password updates fail.
    """
    base_url = _normalize_base_url(require_env('DOLPHINSCHEDULER_BASE_URL'))
    username = require_env('DOLPHINSCHEDULER_USER')
    new_password = require_env('DOLPHINSCHEDULER_NEW_PASSWORD')
    password = get_env('DOLPHINSCHEDULER_PASSWORD', default=new_password)
    admin_id = int(get_env('DOLPHINSCHEDULER_ADMIN_ID', default='1'))
    tenant_id = int(get_env('DOLPHINSCHEDULER_TENANT_ID', default='1'))
    email = get_env('DOLPHINSCHEDULER_ADMIN_EMAIL', default='admin@example.com')
    phone = get_env('DOLPHINSCHEDULER_ADMIN_PHONE', default='')
    token_header = get_env('DOLPHINSCHEDULER_TOKEN_HEADER', default='sessionId')
    retries = int(get_env('DOLPHINSCHEDULER_BOOTSTRAP_RETRIES', default='30'))
    sleep_s = float(get_env('DOLPHINSCHEDULER_BOOTSTRAP_SLEEP', default='2'))

    last_error: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            token, _, _ = _try_login(base_url, username, new_password)
            if token:
                emit_line('DolphinScheduler admin password already set.')
                return 0

            token, user_id, login_response = _try_login(base_url, username, password)
            if not token:
                raise RuntimeError(f'Login failed: {login_response}')

            user_info = _get_json(f'{base_url}/users/get-user-info', headers={token_header: token})
            user_payload = user_info.get('data') if isinstance(user_info.get('data'), dict) else {}
            if not user_payload:
                raise RuntimeError(f'Fetch user info failed: {user_info}')

            update_response = _update_password(
                base_url,
                token_header=token_header,
                token=token,
                username=username,
                new_password=new_password,
                admin_id=user_id or admin_id,
                tenant_id=int(user_payload.get('tenantId', tenant_id)),
                email=str(user_payload.get('email') or email),
                phone=str(user_payload.get('phone') or phone),
                user_type=str(user_payload.get('userType') or 'ADMIN_USER'),
                state=int(user_payload.get('state', 1)),
                queue=str(user_payload.get('queue') or ''),
                time_zone=str(user_payload.get('timeZone') or 'Asia/Shanghai'),
            )
            if not _is_success(update_response):
                raise RuntimeError(f'Password update failed: {update_response}')

            token, _, _ = _try_login(base_url, username, new_password)
            if not token:
                raise RuntimeError('Password update did not apply.')

            emit_line('DolphinScheduler admin password updated.')
            return 0
        except (error.URLError, RuntimeError, ValueError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(sleep_s)
                continue
            break

    emit_line(f'Failed to bootstrap DolphinScheduler admin password: {last_error}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
