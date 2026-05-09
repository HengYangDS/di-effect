"""DolphinDB admin bootstrap command.

Responsibility: bootstrap local/demo DolphinDB admin credentials from environment variables.
Usage: invoke through `di-effect tools dolphindb bootstrap-admin`.
Boundary: DolphinDB admin credential bootstrap only; stack lifecycle stays under
`di-effect tools stacks`.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from typing import Iterable
from typing import Optional
from typing import Sequence

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_float
from di_effect_stdlib.config.env import get_env_int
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


def _run_inline(session: object, script: str) -> None:
    """Run inline."""
    for name in ('run', 'execute', 'run_script'):
        handler = getattr(session, name, None)
        if callable(handler):
            handler(script)
            return
    raise RuntimeError('DolphinDB session run method not found')


def _new_session(url: str, user: str, password: str) -> object:
    """Create session."""
    try:
        return create_dolphindb_session(url, user=user, password=password)
    except DependencyError as exc:
        raise RuntimeError('dolphindb package is required') from exc


def _ddb_string(value: str) -> str:
    escaped = value.replace('\\', '\\\\').replace('"', '\\"')
    return f'"{escaped}"'


def _change_password(session: object, user: str, new_password: str) -> bool:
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
    session = None
    try:
        session = _new_session(url, user, password)
        _run_inline(session, '1+1')
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        return False
    finally:
        if session is not None:
            closer = getattr(session, 'close', None)
            if callable(closer):
                closer()
    return True


def _attempts(retries: int) -> Iterable[int]:
    yield from range(1, retries + 1)


def _iter_passwords(primary: str, bootstrap_raw: str) -> Iterable[str]:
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


def main(  # noqa: C901 - explicit bootstrap flow
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = build_command_plane_tool_text('tools.dolphindb.bootstrap-admin'),
) -> int:
    """Bootstrap the DolphinDB admin password."""
    parsed = parse_no_argument_cli_args(
        sys.argv[1:] if argv is None else argv,
        accepted_positionals=(('bootstrap-admin',),),
    )
    if parsed.help_requested:
        sys.stdout.write(
            f'Usage: {command_name} [bootstrap-admin]\n\n'
            'Bootstrap DolphinDB admin credentials from environment variables.\n'
        )
        return 0
    if parsed.error:
        sys.stderr.write(parsed.error + '\n')
        return 2

    url = str(require_env('DOLPHINDB_URL'))
    user = str(require_env('DOLPHINDB_USER'))
    new_password = str(require_env('DOLPHINDB_NEW_PASSWORD'))
    primary_password = str(get_env('DOLPHINDB_PASSWORD', default=new_password))
    bootstrap_raw = str(get_env('DOLPHINDB_BOOTSTRAP_PASSWORDS', default=''))
    retries = get_env_int('DOLPHINDB_BOOTSTRAP_RETRIES', default=30)
    sleep_s = get_env_float('DOLPHINDB_BOOTSTRAP_SLEEP', default=2.0)
    password_candidates = tuple(_iter_passwords(primary_password, bootstrap_raw))

    for attempt in _attempts(retries):
        if _try_login(url, user, new_password):
            emit_line('DolphinDB admin password already set.')
            return 0
        try:
            for candidate in password_candidates:
                session = None
                try:
                    session = _new_session(url, user, candidate)
                except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
                    if session is not None:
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
