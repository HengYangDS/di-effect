"""Bootstrap DolphinDB admin credentials from environment variables.

Best-effort helper for local/demo stacks. Tries multiple password-change functions to tolerate
DolphinDB version differences.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import require_env

# ============================================================================
# Helpers
# ============================================================================


def _split_host_port(url: str) -> Tuple[str, Optional[int]]:
    """Return split host port.

    Args:
        url (str): DolphinDB URL string.

    Returns:
        Tuple[str, Optional[int]]: Host and optional port.
    """
    stripped = url
    if '://' in stripped:
        stripped = stripped.split('://', 1)[1]
    if ':' not in stripped:
        return url, None
    host, port_raw = stripped.rsplit(':', 1)
    if not port_raw.isdigit():
        return url, None
    return host, int(port_raw)


def _connect(session: object, url: str, user: str, password: str) -> None:
    """Connect.

    Args:
        session (object): DolphinDB session instance.
        url (str): DolphinDB URL.
        user (str): Username.
        password (str): Password.

    Raises:
        TypeError: If the session lacks a connect method.
    """
    host, port = _split_host_port(url)
    connector = getattr(session, 'connect', None)
    if not callable(connector):
        raise TypeError('DolphinDB session has no connect method')
    if port is None:
        connector(url, user, password)
        return
    connector(host, port, user, password)


def _run_inline(session: object, script: str) -> None:
    """Run inline.

    Args:
        session (object): DolphinDB session instance.
        script (str): DolphinDB script to execute.

    Raises:
        RuntimeError: If no supported execution method is available.
    """
    for name in ('run', 'execute', 'run_script'):
        handler = getattr(session, name, None)
        if callable(handler):
            handler(script)
            return
    raise RuntimeError('DolphinDB session run method not found')


def _new_session() -> object:
    """Create session.

    Returns:
        object: DolphinDB session instance.

    Raises:
        RuntimeError: If the dolphindb package is missing.
        TypeError: If a session factory cannot be resolved.
    """
    try:
        import dolphindb  # type: ignore
    except ImportError as exc:
        raise RuntimeError('dolphindb package is required') from exc
    factory = getattr(dolphindb, 'session', None) or getattr(dolphindb, 'Session', None)
    if not callable(factory):
        raise TypeError('dolphindb session factory not found')
    return factory()


def _ddb_string(value: str) -> str:
    """Return DDB string.

    Args:
        value (str): Value to escape.

    Returns:
        str: Escaped DolphinDB string literal.
    """
    escaped = value.replace('\\', '\\\\').replace('"', '\\"')
    return f'"{escaped}"'


def _change_password(session: object, user: str, new_password: str) -> bool:
    """Return change password.

    Args:
        session (object): DolphinDB session instance.
        user (str): Username.
        new_password (str): New password.

    Returns:
        bool: Whether the password was changed.
    """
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
    """Return try login.

    Args:
        url (str): DolphinDB URL.
        user (str): Username.
        password (str): Password.

    Returns:
        bool: Whether login succeeded.
    """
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
    """Return attempts.

    Args:
        retries (int): Maximum retries.

    Yields:
        int: Attempt number.
    """
    for index in range(1, retries + 1):
        yield index


def _iter_passwords(primary: str, bootstrap_raw: str) -> Iterable[str]:
    """Return iter passwords.

    Args:
        primary (str): Primary password.
        bootstrap_raw (str): Comma-separated passwords.

    Yields:
        str: Password candidates.
    """
    yield primary
    for item in (value.strip() for value in bootstrap_raw.split(',')):
        if not item:
            continue
        if item in (primary,):
            continue
        yield item


# ============================================================================
# Main
# ============================================================================


def main() -> int:  # noqa: C901 - explicit bootstrap flow
    """Bootstrap the DolphinDB admin password.

    Returns:
        int: Exit code.
    """
    url = require_env('DOLPHINDB_URL')
    user = require_env('DOLPHINDB_USER')
    new_password = require_env('DOLPHINDB_NEW_PASSWORD')
    primary_password = get_env('DOLPHINDB_PASSWORD', default=new_password)
    bootstrap_raw = get_env('DOLPHINDB_BOOTSTRAP_PASSWORDS', default='')
    retries = int(get_env('DOLPHINDB_BOOTSTRAP_RETRIES', default='30'))
    sleep_s = float(get_env('DOLPHINDB_BOOTSTRAP_SLEEP', default='2'))
    password_candidates = tuple(_iter_passwords(primary_password, bootstrap_raw))

    for attempt in _attempts(retries):
        if _try_login(url, user, new_password):
            emit_line('DolphinDB admin password already set.')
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
                    emit_line('DolphinDB admin password updated.')
                    return 0
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
            if attempt < retries:
                time.sleep(sleep_s)
                continue
        if attempt < retries:
            time.sleep(sleep_s)

    emit_line('Failed to bootstrap DolphinDB admin password.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
