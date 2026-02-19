"""Bootstrap DolphinScheduler admin credentials to admin/DI_Effect_666!.

Best-effort helper for local/demo stacks. Uses the REST API and retries until
the service is available.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
import time
from typing import Dict
from typing import Optional
from typing import Tuple
from urllib import error
from urllib import parse
from urllib import request

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str) -> str:
    """Internal helper for env."""
    value = os.getenv(name)
    if value is None or value == '':
        return default
    return value


def _normalize_base_url(raw: str) -> str:
    """Normalize base url."""
    url = raw.rstrip('/')
    if not url.endswith('/dolphinscheduler'):
        url = f'{url}/dolphinscheduler'
    return url


def _post_form(
    url: str, payload: Dict[str, object], headers: Optional[Dict[str, str]] = None
) -> Dict[str, object]:
    """Internal helper for post form."""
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
    """Return JSON."""
    req = request.Request(url, headers=headers or {})
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _is_success(payload: Dict[str, object]) -> bool:
    """Return whether success."""
    if payload.get('success') is True:
        return True
    return payload.get('code') == 0


def _extract_token(payload: Dict[str, object]) -> Optional[str]:
    """Internal helper for extract token."""
    data = payload.get('data') if isinstance(payload.get('data'), dict) else {}
    for key in ('token', 'sessionId', 'session_id', 'session'):
        value = data.get(key)
        if value:
            return str(value)
    return None


def _extract_user_id(payload: Dict[str, object]) -> Optional[int]:
    """Internal helper for extract user ID."""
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
    """Internal helper for try login."""
    payload = {'userName': username, 'userPassword': password}
    response = _post_form(f'{base_url}/login', payload)
    if not _is_success(response):
        return None, None, response
    return _extract_token(response), _extract_user_id(response), response


def _update_password(  # noqa: PLR0913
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
    """Internal helper for update password."""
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


def main() -> int:
    base_url = _normalize_base_url(
        _env('DOLPHINSCHEDULER_BASE_URL', 'http://localhost:12345/dolphinscheduler')
    )
    username = _env('DOLPHINSCHEDULER_USER', 'admin')
    new_password = _env('DOLPHINSCHEDULER_NEW_PASSWORD', 'DI_Effect_666!')
    password = _env('DOLPHINSCHEDULER_PASSWORD', new_password)
    admin_id = int(_env('DOLPHINSCHEDULER_ADMIN_ID', '1'))
    tenant_id = int(_env('DOLPHINSCHEDULER_TENANT_ID', '1'))
    email = _env('DOLPHINSCHEDULER_ADMIN_EMAIL', 'admin@example.com')
    phone = _env('DOLPHINSCHEDULER_ADMIN_PHONE', '')
    token_header = _env('DOLPHINSCHEDULER_TOKEN_HEADER', 'sessionId')
    retries = int(_env('DOLPHINSCHEDULER_BOOTSTRAP_RETRIES', '30'))
    sleep_s = float(_env('DOLPHINSCHEDULER_BOOTSTRAP_SLEEP', '2'))

    last_error: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            token, _, _ = _try_login(base_url, username, new_password)
            if token:
                print('DolphinScheduler admin password already set.')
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

            print('DolphinScheduler admin password updated to DI_Effect_666!.')
            return 0
        except (error.URLError, RuntimeError, ValueError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(sleep_s)
                continue
            break

    print(f'Failed to bootstrap DolphinScheduler admin password: {last_error}', file=sys.stderr)
    return 1


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    sys.exit(main())
