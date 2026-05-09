"""DolphinScheduler admin bootstrap command.

Responsibility: bootstrap local/demo DolphinScheduler admin credentials from environment variables.
Usage: invoke through `di-effect tools dolphinscheduler bootstrap-admin`.
Boundary: DolphinScheduler admin credential bootstrap only; stack lifecycle stays under
`di-effect tools stacks`.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import time
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast
from urllib import error
from urllib import parse
from urllib import request

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import require_env

# isort: split
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.parsing.no_arguments import parse_no_argument_cli_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_base_url(raw: str) -> str:
    url = raw.rstrip('/')
    if not url.endswith('/dolphinscheduler'):
        url = f'{url}/dolphinscheduler'
    return url


def _post_form(
    url: str, payload: Dict[str, object], headers: Optional[Dict[str, str]] = None
) -> Dict[str, object]:
    url = _validate_http_url(url)
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {})  # noqa: S310
    try:
        with request.urlopen(req, timeout=10) as resp:  # noqa: S310
            body = resp.read().decode('utf-8')
    except error.HTTPError as exc:
        body_bytes = exc.read() if hasattr(exc, 'read') else None
        body = body_bytes.decode('utf-8') if body_bytes else str(exc)
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _get_json(url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, object]:
    url = _validate_http_url(url)
    req = request.Request(url, headers=headers or {})  # noqa: S310
    with request.urlopen(req, timeout=10) as resp:  # noqa: S310
        body = resp.read().decode('utf-8')
    try:
        return json.loads(body)
    except ValueError:
        return {'raw': body}


def _is_success(payload: Dict[str, object]) -> bool:
    if payload.get('success') is True:
        return True
    return payload.get('code') == 0


def _validate_http_url(url: str) -> str:
    parsed = parse.urlsplit(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise RuntimeError('DolphinScheduler URL must be an http(s) URL')
    return url


def _is_auth_error(payload: Dict[str, object]) -> bool:
    code = payload.get('code')
    if code in (10013, '10013'):
        return True
    message = str(payload.get('msg') or '').lower()
    return 'password error' in message or 'user name or password error' in message


def _extract_token(payload: Dict[str, object]) -> Optional[str]:
    raw_data = payload.get('data')
    data = cast(Dict[str, object], raw_data) if isinstance(raw_data, dict) else {}
    for key in ('token', 'sessionId', 'session_id', 'session'):
        value = data.get(key)
        if value:
            return str(value)
    return None


def _extract_user_id(payload: Dict[str, object]) -> Optional[int]:
    raw_data = payload.get('data')
    data = cast(Dict[str, object], raw_data) if isinstance(raw_data, dict) else {}
    for key in ('userId', 'user_id', 'id'):
        value = data.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _coerce_int(raw: object, default: int) -> int:
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.strip():
        return int(raw)
    return default


def _try_login(
    base_url: str, username: str, password: str
) -> Tuple[Optional[str], Optional[int], Dict[str, object]]:
    payload: Dict[str, object] = {'userName': username, 'userPassword': password}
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
    headers = {token_header: token}
    payload: Dict[str, object] = {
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


def main(  # noqa: C901 - explicit bootstrap flow
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.dolphinscheduler.bootstrap-admin'),
) -> int:
    """Bootstrap the DolphinScheduler admin password."""
    parsed = parse_no_argument_cli_args(sys.argv[1:] if argv is None else argv)
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name}\n\n'
            'Bootstrap DolphinScheduler admin credentials from environment variables.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2

    base_url = _normalize_base_url(str(require_env('DOLPHINSCHEDULER_BASE_URL')))
    username = str(require_env('DOLPHINSCHEDULER_USER'))
    new_password = str(require_env('DOLPHINSCHEDULER_NEW_PASSWORD'))
    password = str(get_env('DOLPHINSCHEDULER_PASSWORD', default=new_password))
    admin_id = int(str(get_env('DOLPHINSCHEDULER_ADMIN_ID', default='1')))
    tenant_id = int(str(get_env('DOLPHINSCHEDULER_TENANT_ID', default='1')))
    email = str(get_env('DOLPHINSCHEDULER_ADMIN_EMAIL', default='admin@example.com'))
    phone = str(get_env('DOLPHINSCHEDULER_ADMIN_PHONE', default=''))
    token_header = str(get_env('DOLPHINSCHEDULER_TOKEN_HEADER', default='sessionId'))
    retries = int(str(get_env('DOLPHINSCHEDULER_BOOTSTRAP_RETRIES', default='30')))
    sleep_s = float(str(get_env('DOLPHINSCHEDULER_BOOTSTRAP_SLEEP', default='2')))
    strict_mode = str(
        get_env('DOLPHINSCHEDULER_BOOTSTRAP_STRICT', default='0')
    ).strip().lower() in {
        '1',
        'true',
        'yes',
        'on',
    }

    last_error: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            token, _, _ = _try_login(base_url, username, new_password)
            if token:
                emit_line('DolphinScheduler admin password already set.')
                return 0

            token, user_id, login_response = _try_login(base_url, username, password)
            if not token:
                if _is_auth_error(login_response) and not strict_mode:
                    emit_line(
                        'DolphinScheduler admin credentials do not match configured values; '
                        'skipping bootstrap because DOLPHINSCHEDULER_BOOTSTRAP_STRICT is disabled.'
                    )
                    return 0
                raise RuntimeError(f'Login failed: {login_response}')

            user_info = _get_json(f'{base_url}/users/get-user-info', headers={token_header: token})
            raw_user_payload = user_info.get('data')
            user_payload = (
                cast(Dict[str, object], raw_user_payload)
                if isinstance(raw_user_payload, dict)
                else {}
            )
            if not user_payload:
                raise RuntimeError(f'Fetch user info failed: {user_info}')

            update_response = _update_password(
                base_url,
                token_header=token_header,
                token=token,
                username=username,
                new_password=new_password,
                admin_id=user_id or admin_id,
                tenant_id=_coerce_int(user_payload.get('tenantId'), tenant_id),
                email=str(user_payload.get('email') or email),
                phone=str(user_payload.get('phone') or phone),
                user_type=str(user_payload.get('userType') or 'ADMIN_USER'),
                state=_coerce_int(user_payload.get('state'), 1),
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
