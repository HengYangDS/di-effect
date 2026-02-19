"""Bootstrap DolphinDB admin credentials to admin/DI_Effect_666!.

Best-effort helper for local/demo stacks. Tries multiple password-change
functions to tolerate DolphinDB version differences.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import time
from typing import Iterable
from typing import Optional
from typing import Tuple

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str) -> str:
    """Internal helper for env."""
    value = os.getenv(name)
    if value is None or value == '':
        return default
    return value


def _split_host_port(url: str) -> Tuple[str, Optional[int]]:
    """Internal helper for split host port."""
    stripped = url
    if '://' in stripped:
        stripped = stripped.split('://', 1)[1]
    if ':' not in stripped:
        return url, None
    host, port_raw = stripped.rsplit(':', 1)
    if not port_raw.isdigit():
        return url, None
    return host, int(port_raw)


def _connect(session, url: str, user: str, password: str) -> None:
    """Internal helper for connect."""
    host, port = _split_host_port(url)
    connector = getattr(session, 'connect', None)
    if not callable(connector):
        raise TypeError('DolphinDB session has no connect method')
    if port is None:
        connector(url, user, password)
        return
    connector(host, port, user, password)


def _run_inline(session, script: str) -> None:
    """Internal helper for run inline."""
    for name in ('run', 'execute', 'run_script'):
        handler = getattr(session, name, None)
        if callable(handler):
            handler(script)
            return
    raise RuntimeError('DolphinDB session run method not found')


def _new_session():
    """Create session."""
    try:
        import dolphindb  # type: ignore
    except ImportError as exc:
        raise RuntimeError('dolphindb package is required') from exc
    factory = getattr(dolphindb, 'session', None) or getattr(dolphindb, 'Session', None)
    if not callable(factory):
        raise TypeError('dolphindb session factory not found')
    return factory()


def _ddb_string(value: str) -> str:
    """Internal helper for ddb string."""
    escaped = value.replace('\\', '\\\\').replace('"', '\\"')
    return f'"{escaped}"'


def _change_password(session, user: str, new_password: str) -> bool:
    """Internal helper for change password."""
    user_literal = _ddb_string(user)
    password_literal = _ddb_string(new_password)
    candidates = (
        f'resetPwd({user_literal}, {password_literal});',
        f'changePassword({user_literal}, {password_literal});',
        f'alterUser({user_literal}, {password_literal});',
        f'updateUser({user_literal}, {password_literal});',
        f'passwd({user_literal}, {password_literal});',
        f'alterUserPassword({user_literal}, {password_literal});',
    )
    for statement in candidates:
        try:
            _run_inline(session, statement)
        except (AttributeError, RuntimeError, TypeError, ValueError):
            continue
        return True
    return False


def _try_login(url: str, user: str, password: str) -> bool:
    """Internal helper for try login."""
    session = _new_session()
    try:
        _connect(session, url, user, password)
        _run_inline(session, '1+1')
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        return False
    finally:
        closer = getattr(session, 'close', None)
        if callable(closer):
            closer()
    return True


def _attempts(retries: int) -> Iterable[int]:
    """Internal helper for attempts."""
    for index in range(1, retries + 1):
        yield index


def _iter_passwords(primary: str, legacy_raw: str) -> Iterable[str]:
    """Internal helper for iter passwords."""
    yield primary
    for item in (value.strip() for value in legacy_raw.split(',')):
        if not item:
            continue
        if item in (primary,):
            continue
        yield item


def main() -> int:  # noqa: C901
    url = _env('DOLPHINDB_URL', 'localhost:8848')
    user = _env('DOLPHINDB_USER', 'admin')
    new_password = _env('DOLPHINDB_NEW_PASSWORD', 'DI_Effect_666!')
    primary_password = _env('DOLPHINDB_PASSWORD', new_password)
    legacy_raw = _env('DOLPHINDB_LEGACY_PASSWORDS', '123456')
    retries = int(_env('DOLPHINDB_BOOTSTRAP_RETRIES', '30'))
    sleep_s = float(_env('DOLPHINDB_BOOTSTRAP_SLEEP', '2'))
    password_candidates = tuple(_iter_passwords(primary_password, legacy_raw))

    for attempt in _attempts(retries):
        if _try_login(url, user, new_password):
            print('DolphinDB admin password already set.')
            return 0
        try:
            for candidate in password_candidates:
                session = _new_session()
                try:
                    _connect(session, url, user, candidate)
                except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
                    closer = getattr(session, 'close', None)
                    if callable(closer):
                        closer()
                    continue
                changed = _change_password(session, user, new_password)
                closer = getattr(session, 'close', None)
                if callable(closer):
                    closer()
                if changed and _try_login(url, user, new_password):
                    print('DolphinDB admin password updated to DI_Effect_666!.')
                    return 0
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
            if attempt < retries:
                time.sleep(sleep_s)
                continue
        if attempt < retries:
            time.sleep(sleep_s)

    print('Failed to bootstrap DolphinDB admin password.', file=sys.stderr)
    return 1


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    sys.exit(main())
