"""Bootstrap DolphinScheduler admin credentials to admin/LinusTorvalds666!.

Best-effort helper for local/demo stacks. Uses the REST API and retries until
the service is available.
"""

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


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is None or value == '':
        return default
    return value


def _normalize_base_url(raw: str) -> str:
    url = raw.rstrip('/')
    if not url.endswith('/dolphinscheduler'):
        url = f'{url}/dolphinscheduler'
    return url


def _post_form(url: str, payload: Dict[str, object], headers: Optional[Dict[str, str]] = None) -> Dict[str, object]:
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {})
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _is_success(payload: Dict[str, object]) -> bool:
    if payload.get('success') is True:
        return True
    return payload.get('code') == 0


def _extract_token(payload: Dict[str, object]) -> Optional[str]:
    data = payload.get('data') if isinstance(payload.get('data'), dict) else {}
    for key in ('token', 'sessionId', 'session_id', 'session'):
        value = data.get(key)
        if value:
            return str(value)
    return None


def _extract_user_id(payload: Dict[str, object]) -> Optional[int]:
    data = payload.get('data') if isinstance(payload.get('data'), dict) else {}
    for key in ('userId', 'user_id', 'id'):
        value = data.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _try_login(base_url: str, username: str, password: str) -> Tuple[Optional[str], Optional[int], Dict[str, object]]:
    payload = {'userName': username, 'userPassword': password}
    response = _post_form(f'{base_url}/login', payload)
    if not _is_success(response):
        return None, None, response
    return _extract_token(response), _extract_user_id(response), response


def _update_password(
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
) -> Dict[str, object]:
    headers = {token_header: token}
    payload = {
        'id': admin_id,
        'userName': username,
        'userPassword': new_password,
        'tenantId': tenant_id,
        'email': email,
        'phone': phone,
    }
    return _post_form(f'{base_url}/users/update', payload, headers=headers)


def _iter_passwords(primary: str, legacy_raw: str):
    yield primary
    for item in (value.strip() for value in legacy_raw.split(',')):
        if not item:
            continue
        if item in (primary,):
            continue
        yield item


def main() -> int:
    base_url = _normalize_base_url(_env('DOLPHINSCHEDULER_BASE_URL', 'http://localhost:12345/dolphinscheduler'))
    username = _env('DOLPHINSCHEDULER_USER', 'admin')
    new_password = _env('DOLPHINSCHEDULER_NEW_PASSWORD', 'LinusTorvalds666!')
    primary_password = _env('DOLPHINSCHEDULER_PASSWORD', new_password)
    legacy_raw = _env('DOLPHINSCHEDULER_LEGACY_PASSWORDS', 'dolphinscheduler123')
    admin_id = int(_env('DOLPHINSCHEDULER_ADMIN_ID', '1'))
    tenant_id = int(_env('DOLPHINSCHEDULER_TENANT_ID', '1'))
    email = _env('DOLPHINSCHEDULER_ADMIN_EMAIL', 'admin@example.com')
    phone = _env('DOLPHINSCHEDULER_ADMIN_PHONE', '')
    token_header = _env('DOLPHINSCHEDULER_TOKEN_HEADER', 'token')
    retries = int(_env('DOLPHINSCHEDULER_BOOTSTRAP_RETRIES', '30'))
    sleep_s = float(_env('DOLPHINSCHEDULER_BOOTSTRAP_SLEEP', '2'))
    password_candidates = tuple(_iter_passwords(primary_password, legacy_raw))

    last_error: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            token, _, _ = _try_login(base_url, username, new_password)
            if token:
                print('DolphinScheduler admin password already set.')
                return 0

            token = None
            user_id = None
            login_response: Dict[str, object] = {}
            for candidate in password_candidates:
                token, user_id, login_response = _try_login(base_url, username, candidate)
                if token:
                    break
            if not token:
                raise RuntimeError(f'Login failed: {login_response}')

            update_response = _update_password(
                base_url,
                token_header=token_header,
                token=token,
                username=username,
                new_password=new_password,
                admin_id=user_id or admin_id,
                tenant_id=tenant_id,
                email=email,
                phone=phone,
            )
            if not _is_success(update_response):
                raise RuntimeError(f'Password update failed: {update_response}')

            token, _, _ = _try_login(base_url, username, new_password)
            if not token:
                raise RuntimeError('Password update did not apply.')

            print('DolphinScheduler admin password updated to LinusTorvalds666!.')
            return 0
        except (error.URLError, RuntimeError, ValueError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(sleep_s)
                continue
            break

    print(f'Failed to bootstrap DolphinScheduler admin password: {last_error}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())

