"""Temporal runtime administration helpers.

Responsibility: execute concrete Temporal schema and namespace administration commands.
Usage: import from the Temporal admin command module.
Boundary: Temporal admin subprocess execution only; CLI binding and scheduling stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_governance.runtime.temporal.namespace import CANONICAL_NAMESPACE
from di_effect_governance.runtime.temporal.namespace import evaluate_namespace_policy
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.tool_stack.defaults import TEMPORAL_ADMIN_TOOLS_SERVICE

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SQL_PLUGIN = 'postgres12'
DEFAULT_SQL_PORT = '5432'
DEFAULT_TEMPORAL_DB = 'temporal'
DEFAULT_VISIBILITY_DB = 'temporal_visibility'
DEFAULT_SCHEMA_ROOT = '/etc/temporal/schema/postgresql/v12'
DEFAULT_TEMPORAL_ADDRESS = 'localhost:7233'
DEFAULT_NAMESPACE_RETENTION = '168h'

# ============================================================================
# Public API
# ============================================================================


def setup_postgres_from_env(args: object) -> int:
    """Initialize and update Temporal PostgreSQL schemas from CLI/env values."""
    config = _setup_postgres_config(args)
    commands = _build_setup_postgres_commands(config)
    if _arg_bool(args, 'dry_run'):
        _emit_admin_dry_run('Temporal PostgreSQL schema initialization', commands)
        return 0
    return _run_admin_commands(
        commands,
        timeout_seconds=_arg_int(args, 'timeout_seconds', default=120),
        success_message='Temporal PostgreSQL schemas initialized.',
    )


def create_namespace_from_env(args: object) -> int:
    """Create the governed Temporal namespace from CLI/env values when missing."""
    namespace = _arg_text(
        args,
        'namespace',
        env_names=('TEMPORAL_NAMESPACE', 'DEFAULT_NAMESPACE', 'AUTONOMY_TEMPORAL_NAMESPACE'),
        default=CANONICAL_NAMESPACE,
    )
    policy = evaluate_namespace_policy(
        temporal_namespace=namespace,
        allow_noncanonical=_arg_bool(args, 'allow_noncanonical_namespace'),
    )
    if bool(policy.get('violated')):
        emit_line(
            'Temporal namespace violates repository policy: {}'.format(policy.get('namespace')),
            file=sys.stderr,
            level='error',
        )
        return 2

    address = _arg_text(
        args,
        'address',
        env_names=('TEMPORAL_ADDRESS', 'AUTONOMY_TEMPORAL_ADDRESS'),
        default=DEFAULT_TEMPORAL_ADDRESS,
    )
    timeout_seconds = _arg_int(args, 'timeout_seconds', default=30)
    describe_command = _build_namespace_describe_command(address=address, namespace=namespace)
    create_command = _build_namespace_create_command(
        address=address,
        namespace=namespace,
        retention=_arg_text(
            args,
            'retention',
            env_names=('TEMPORAL_NAMESPACE_RETENTION', 'DEFAULT_NAMESPACE_RETENTION'),
            default=DEFAULT_NAMESPACE_RETENTION,
        ),
        description=_arg_text(
            args,
            'description',
            env_names=('TEMPORAL_NAMESPACE_DESCRIPTION',),
            default='',
        ),
        owner_email=_arg_text(
            args,
            'owner_email',
            env_names=('TEMPORAL_NAMESPACE_OWNER_EMAIL',),
            default='',
        ),
        data=_arg_text(args, 'data', env_names=('TEMPORAL_NAMESPACE_DATA',), default=''),
    )
    commands = (
        ('describe namespace', describe_command),
        ('create namespace', create_command),
    )
    if _arg_bool(args, 'dry_run'):
        _emit_admin_dry_run('Temporal namespace convergence', commands)
        return 0

    describe = _run_admin_command(describe_command, timeout_seconds=timeout_seconds)
    if command_exit_code(describe) == 0:
        emit_line(f'Temporal namespace already exists: {namespace}')
        return 0
    return _run_admin_commands(
        (('create namespace', create_command),),
        timeout_seconds=timeout_seconds,
        success_message=f'Temporal namespace converged: {namespace}',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _setup_postgres_config(args: object) -> Dict[str, str]:
    return {
        'plugin': _arg_text(
            args, 'plugin', env_names=('TEMPORAL_SQL_PLUGIN',), default=DEFAULT_SQL_PLUGIN
        ),
        'endpoint': _arg_text(
            args,
            'endpoint',
            env_names=('POSTGRES_SEEDS', 'TEMPORAL_POSTGRES_HOST'),
            default='temporal-postgres',
        ),
        'port': _arg_text(
            args, 'port', env_names=('DB_PORT', 'TEMPORAL_POSTGRES_PORT'), default=DEFAULT_SQL_PORT
        ),
        'user': _arg_text(
            args,
            'user',
            env_names=('POSTGRES_USER', 'SQL_USER', 'TEMPORAL_POSTGRES_USER'),
            default='temporal',
        ),
        'password': _arg_text(
            args,
            'password',
            env_names=('POSTGRES_PWD', 'SQL_PASSWORD', 'TEMPORAL_POSTGRES_PASSWORD'),
            default='',
        ),
        'database': _arg_text(
            args, 'database', env_names=('DB', 'TEMPORAL_POSTGRES_DB'), default=DEFAULT_TEMPORAL_DB
        ),
        'visibility_db': _arg_text(
            args,
            'visibility_db',
            env_names=('VISIBILITY_DB', 'TEMPORAL_VISIBILITY_DB'),
            default=DEFAULT_VISIBILITY_DB,
        ),
        'schema_root': _arg_text(
            args, 'schema_root', env_names=('TEMPORAL_SCHEMA_ROOT',), default=DEFAULT_SCHEMA_ROOT
        ),
    }


def _build_setup_postgres_commands(config: Dict[str, str]) -> Tuple[Tuple[str, List[str]], ...]:
    temporal_schema_dir = config['schema_root'].rstrip('/') + '/temporal/versioned'
    visibility_schema_dir = config['schema_root'].rstrip('/') + '/visibility/versioned'
    return (
        (
            'setup temporal schema',
            [
                *_sql_tool_base(config),
                '--db',
                config['database'],
                'setup-schema',
                '-v',
                '0.0',
            ],
        ),
        (
            'update temporal schema',
            [
                *_sql_tool_base(config),
                '--db',
                config['database'],
                'update-schema',
                '-d',
                temporal_schema_dir,
            ],
        ),
        (
            'setup visibility schema',
            [
                *_sql_tool_base(config),
                '--db',
                config['visibility_db'],
                'setup-schema',
                '-v',
                '0.0',
            ],
        ),
        (
            'update visibility schema',
            [
                *_sql_tool_base(config),
                '--db',
                config['visibility_db'],
                'update-schema',
                '-d',
                visibility_schema_dir,
            ],
        ),
    )


def _sql_tool_base(config: Dict[str, str]) -> List[str]:
    command = [
        'temporal-sql-tool',
        '--plugin',
        config['plugin'],
        '--ep',
        config['endpoint'],
        '-p',
        config['port'],
        '-u',
        config['user'],
    ]
    password = config.get('password', '')
    if password:
        command.extend(['--pw', password])
    return command


def _build_namespace_describe_command(*, address: str, namespace: str) -> List[str]:
    return [
        'temporal',
        '--address',
        address,
        'operator',
        'namespace',
        'describe',
        '--namespace',
        namespace,
    ]


def _build_namespace_create_command(
    *,
    address: str,
    namespace: str,
    retention: str,
    description: str,
    owner_email: str,
    data: str,
) -> List[str]:
    command = [
        'temporal',
        '--address',
        address,
        'operator',
        'namespace',
        'create',
        '--namespace',
        namespace,
        '--retention',
        retention,
    ]
    if description:
        command.extend(['--description', description])
    if owner_email:
        command.extend(['--owner-email', owner_email])
    if data:
        command.extend(['--data', data])
    return command


def _run_admin_commands(
    commands: Sequence[Tuple[str, Sequence[str]]],
    *,
    timeout_seconds: int,
    success_message: str,
) -> int:
    for label, command in commands:
        result = _run_admin_command(command, timeout_seconds=timeout_seconds)
        exit_code = command_exit_code(result)
        if exit_code != 0:
            emit_line(
                'Temporal admin {} failed on {}: {}'.format(
                    TEMPORAL_ADMIN_TOOLS_SERVICE,
                    label,
                    command_detail(result) or 'no detail',
                ),
                file=sys.stderr,
                level='error',
            )
            return exit_code
    emit_line(success_message)
    return 0


def _run_admin_command(command: Sequence[str], *, timeout_seconds: int) -> object:
    try:
        return run_command(
            command,
            capture_output=True,
            check=False,
            timeout=float(timeout_seconds),
        )
    except OSError as exc:
        return _process_failure(127, str(exc))
    except ValueError as exc:
        return _process_failure(2, str(exc))
    except subprocess.TimeoutExpired as exc:
        return _process_failure(124, command_detail(exc) or str(exc))


def _process_failure(exit_code: int, stderr: str) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess((), int(exit_code), '', str(stderr or ''))


def _emit_admin_dry_run(title: str, commands: Sequence[Tuple[str, Sequence[str]]]) -> None:
    emit_line(f'{title}: dry-run')
    for label, command in commands:
        emit_line('- {}: {}'.format(label, ' '.join(_redact_command(command))))


def _redact_command(command: Sequence[str]) -> List[str]:
    redacted: List[str] = []
    skip_next = False
    for token in command:
        text = str(token)
        if skip_next:
            redacted.append('***')
            skip_next = False
            continue
        redacted.append(text)
        if text in {'--pw', '--password'}:
            skip_next = True
    return redacted


def _arg_text(
    args: object,
    attr: str,
    *,
    env_names: Sequence[str],
    default: str,
) -> str:
    raw = getattr(args, attr, '')
    token = str(raw or '').strip()
    if token:
        return token
    for name in env_names:
        value = str(os.environ.get(name, '') or '').strip()
        if value:
            return value
    return default


def _arg_int(args: object, attr: str, *, default: int) -> int:
    raw = getattr(args, attr, default)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = int(default)
    return max(1, value)


def _arg_bool(args: object, attr: str) -> bool:
    return bool(getattr(args, attr, False))
