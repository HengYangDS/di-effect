"""Reconcile canonical shared service accounts across local tool stack state.

Responsibility: Ensure canonical shared usernames can authenticate against retained local state.
Usage: Invoke via ``python -m scripts.maintenance.reconcile_tools_service_accounts``.
Boundary: Uses local Docker compose services only; does not delete state directories.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import DATAHUB_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import INTEGRATION_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
LEGACY_SERVICE_USER_DEFAULT = 'user'
SERVICE_USER_MASTER_KEY = 'DI_EFFECT_TOOLS_SERVICE_USER'
SERVICE_PASSWORD_MASTER_KEY = 'DI_EFFECT_TOOLS_SERVICE_PASSWORD'
INTEGRATION_COMPOSE = INTEGRATION_COMPOSE_REL
LINEAGE_COMPOSE = LINEAGE_COMPOSE_REL
DATAHUB_COMPOSE = DATAHUB_COMPOSE_REL

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Reconcile canonical shared service accounts across retained local tool state.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    env_file: Optional[str] = typer.Option(
        None,
        '--env-file',
        help='Tools env file override. Defaults to the canonical local/example resolution.',
    ),
    legacy_service_user: str = typer.Option(
        LEGACY_SERVICE_USER_DEFAULT,
        '--legacy-service-user',
        help='Legacy local service username used to reach retained state before canonical migration.',
    ),
    start_stacks: bool = typer.Option(
        True,
        '--start-stacks/--no-start-stacks',
        help='Start the minimum compose services needed before reconciliation.',
    ),
    verify: bool = typer.Option(
        True,
        '--verify/--no-verify',
        help='Verify canonical credentials after reconciliation.',
    ),
) -> int:
    """Run reconciliation for retained local service accounts."""
    args = SimpleNamespace(
        env_file=env_file,
        legacy_service_user=legacy_service_user,
        start_stacks=start_stacks,
        verify=verify,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute reconciliation flow."""
    legacy_service_user = str(args.legacy_service_user or '').strip()
    if not legacy_service_user:
        raise typer.BadParameter('--legacy-service-user must be non-empty')
    if not find_executable('docker'):
        emit_line('docker CLI not found; cannot reconcile local tool service accounts.')
        return 1

    root = repo_root()
    env_path = resolve_tools_env_cli_file(root, args.env_file)
    if env_path is None:
        emit_line('Tools env file not found.')
        return 1
    env_values = load_env_file(env_path)
    service_user = _require_env_value(env_values, SERVICE_USER_MASTER_KEY)
    service_password = _require_env_value(env_values, SERVICE_PASSWORD_MASTER_KEY)

    if bool(args.start_stacks):
        if _compose_up(root, env_path, INTEGRATION_COMPOSE, ('postgres', 'mysql', 'rabbitmq')) != 0:
            return 1
        if _compose_up(root, env_path, LINEAGE_COMPOSE, ('marquez-db',)) != 0:
            return 1
        if _compose_up(root, env_path, DATAHUB_COMPOSE, ('mysql',)) != 0:
            return 1

    if (
        _retry(
            'integration postgres role',
            lambda: _ensure_postgres_role(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
                service_name='postgres',
                legacy_service_user=legacy_service_user,
                role_name=service_user,
                role_password=service_password,
                db_name=_require_env_value(env_values, 'DI_EFFECT_IT_POSTGRES_DB'),
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'integration mysql users',
            lambda: _ensure_mysql_users(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
                service_name='mysql',
                db_name=_require_env_value(env_values, 'DI_EFFECT_IT_MYSQL_DATABASE'),
                user_specs=_integration_mysql_user_specs(env_values),
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'integration rabbitmq user',
            lambda: _ensure_rabbitmq_user(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'lineage postgres role',
            lambda: _ensure_postgres_role(
                root=root,
                env_path=env_path,
                compose_file=LINEAGE_COMPOSE,
                service_name='marquez-db',
                legacy_service_user=legacy_service_user,
                role_name=_require_env_value(env_values, 'MARQUEZ_DB_USER'),
                role_password=_require_env_value(env_values, 'MARQUEZ_DB_PASSWORD'),
                db_name=_require_env_value(env_values, 'MARQUEZ_DB_NAME'),
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'datahub mysql users',
            lambda: _ensure_mysql_users(
                root=root,
                env_path=env_path,
                compose_file=DATAHUB_COMPOSE,
                service_name='mysql',
                db_name=_require_env_value(env_values, 'DATAHUB_DB_NAME'),
                user_specs=_datahub_mysql_user_specs(env_values),
            ),
        )
        != 0
    ):
        return 1

    if not bool(args.verify):
        emit_line('Service-account reconciliation completed without verification.')
        return 0

    if (
        _retry(
            'integration postgres verify',
            lambda: _verify_postgres_login(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
                service_name='postgres',
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'integration mysql verify',
            lambda: _verify_mysql_login(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
                service_name='mysql',
                user_env='MYSQL_USER',
                password_env='MYSQL_PASSWORD',
                db_env='MYSQL_DATABASE',
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'integration rabbitmq verify',
            lambda: _verify_rabbitmq_login(
                root=root,
                env_path=env_path,
                compose_file=INTEGRATION_COMPOSE,
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'lineage postgres verify',
            lambda: _verify_postgres_login(
                root=root,
                env_path=env_path,
                compose_file=LINEAGE_COMPOSE,
                service_name='marquez-db',
            ),
        )
        != 0
    ):
        return 1
    if (
        _retry(
            'datahub mysql verify',
            lambda: _verify_mysql_login(
                root=root,
                env_path=env_path,
                compose_file=DATAHUB_COMPOSE,
                service_name='mysql',
                user_env='MYSQL_USER',
                password_env='MYSQL_PASSWORD',
                db_env='MYSQL_DATABASE',
            ),
        )
        != 0
    ):
        return 1

    emit_line('Canonical shared service accounts are reconciled and verified.')
    return 0


def _require_env_value(values: Dict[str, str], key: str) -> str:
    """Return one required env value or raise a CLI error."""
    value = str(values.get(key, '') or '').strip()
    if value:
        return value
    message = '{0} must be set in the tools env file.'.format(key)
    raise typer.BadParameter(message)


def _compose_base_args(root: Path, env_path: Path, compose_file: str) -> List[str]:
    """Build docker compose base args for one tracked compose file."""
    compose_path = (root / compose_file).resolve()
    return [
        'docker',
        'compose',
        '--env-file',
        str(env_path),
        '-f',
        str(compose_path),
    ]


def _compose_up(root: Path, env_path: Path, compose_file: str, services: Sequence[str]) -> int:
    """Start one compose slice."""
    command = [*_compose_base_args(root, env_path, compose_file), 'up', '-d', *services]
    result = _safe_run(command, cwd=root)
    return _emit_result(
        result,
        success_label='Started {0}'.format(', '.join(services)),
        failure_label='Failed to start compose services',
    )


def _compose_exec(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
    service_name: str,
    shell_script: str,
    input_text: Optional[str] = None,
) -> Dict[str, object]:
    """Run one shell command inside a compose service."""
    command = [
        *_compose_base_args(root, env_path, compose_file),
        'exec',
        '-T',
        service_name,
        'sh',
        '-lc',
        shell_script,
    ]
    return _safe_run(command, cwd=root, input_text=input_text)


def _ensure_postgres_role(  # noqa: PLR0913
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
    service_name: str,
    legacy_service_user: str,
    role_name: str,
    role_password: str,
    db_name: str,
) -> int:
    """Ensure one Postgres role can authenticate against retained state."""
    shell_script = _build_postgres_admin_shell(legacy_service_user)
    sql_text = _build_postgres_role_sql(
        role_name=role_name,
        role_password=role_password,
        db_name=db_name,
    )
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name=service_name,
        shell_script=shell_script,
        input_text=sql_text,
    )
    return _emit_result(
        result,
        success_label='Ensured Postgres role `{0}` in {1}'.format(role_name, service_name),
        failure_label='Failed to ensure Postgres role `{0}` in {1}'.format(role_name, service_name),
    )


def _ensure_mysql_users(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
    service_name: str,
    db_name: str,
    user_specs: Sequence[tuple],
) -> int:
    """Ensure one or more MySQL users exist with the expected password."""
    sql_text = _build_mysql_user_sql(db_name=db_name, user_specs=user_specs)
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name=service_name,
        shell_script='exec mysql -u root -p"$MYSQL_ROOT_PASSWORD"',
        input_text=sql_text,
    )
    return _emit_result(
        result,
        success_label='Ensured MySQL users in {0}'.format(service_name),
        failure_label='Failed to ensure MySQL users in {0}'.format(service_name),
    )


def _ensure_rabbitmq_user(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
) -> int:
    """Ensure the canonical RabbitMQ user exists and has default-vhost permissions."""
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name='rabbitmq',
        shell_script=_build_rabbitmq_reconcile_script(),
    )
    return _emit_result(
        result,
        success_label='Ensured RabbitMQ canonical user',
        failure_label='Failed to ensure RabbitMQ canonical user',
    )


def _verify_postgres_login(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
    service_name: str,
) -> int:
    """Verify the canonical Postgres login can connect."""
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name=service_name,
        shell_script='export PGPASSWORD="$POSTGRES_PASSWORD"; exec psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT current_user;"',
    )
    return _emit_result(
        result,
        success_label='Verified Postgres login for {0}'.format(service_name),
        failure_label='Failed to verify Postgres login for {0}'.format(service_name),
    )


def _verify_mysql_login(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
    service_name: str,
    user_env: str,
    password_env: str,
    db_env: str,
) -> int:
    """Verify one MySQL login can connect."""
    shell_script = (
        'exec mysql -u "${' + user_env + '}" '
        '-p"${' + password_env + '}" '
        '-D "${' + db_env + '}" '
        '-e "SELECT CURRENT_USER();"'
    )
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name=service_name,
        shell_script=shell_script,
    )
    return _emit_result(
        result,
        success_label='Verified MySQL login for {0}'.format(service_name),
        failure_label='Failed to verify MySQL login for {0}'.format(service_name),
    )


def _verify_rabbitmq_login(
    *,
    root: Path,
    env_path: Path,
    compose_file: str,
) -> int:
    """Verify the canonical RabbitMQ user can authenticate."""
    result = _compose_exec(
        root=root,
        env_path=env_path,
        compose_file=compose_file,
        service_name='rabbitmq',
        shell_script='exec rabbitmqctl authenticate_user "$RABBITMQ_DEFAULT_USER" "$RABBITMQ_DEFAULT_PASS"',
    )
    return _emit_result(
        result,
        success_label='Verified RabbitMQ login',
        failure_label='Failed to verify RabbitMQ login',
    )


def _build_postgres_admin_shell(legacy_service_user: str) -> str:
    """Build one shell snippet that locates a writable Postgres role."""
    escaped_legacy = str(legacy_service_user).replace("'", "'\"'\"'")
    return (
        'set -e; '
        'admin_role=""; '
        'for candidate in "$POSTGRES_USER" \'' + escaped_legacy + "' postgres; do "
        '  if [ -z "$candidate" ]; then continue; fi; '
        '  if PGPASSWORD="$POSTGRES_PASSWORD" psql -v ON_ERROR_STOP=1 -U "$candidate" -d "$POSTGRES_DB" -c "SELECT 1" >/dev/null 2>&1; then '
        '    admin_role="$candidate"; '
        '    break; '
        '  fi; '
        'done; '
        'if [ -z "$admin_role" ]; then echo "No writable Postgres role available." >&2; exit 1; fi; '
        'export PGPASSWORD="$POSTGRES_PASSWORD"; '
        'exec psql -v ON_ERROR_STOP=1 -U "$admin_role" -d "$POSTGRES_DB"'
    )


def _build_postgres_role_sql(*, role_name: str, role_password: str, db_name: str) -> str:
    """Build idempotent SQL for one canonical Postgres role."""
    role_ident = _pg_identifier(role_name)
    db_ident = _pg_identifier(db_name)
    role_literal = _pg_literal(role_name)
    password_literal = _pg_literal(role_password)
    create_sql = _pg_literal(
        'CREATE ROLE {0} LOGIN PASSWORD {1}'.format(role_ident, password_literal)
    )
    alter_sql = _pg_literal(
        'ALTER ROLE {0} LOGIN PASSWORD {1}'.format(role_ident, password_literal)
    )
    return '\n'.join(
        [
            'DO $$',
            'BEGIN',
            '  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {0}) THEN'.format(
                role_literal
            ),
            '    EXECUTE {0};'.format(create_sql),
            '  END IF;',
            'END $$;',
            'DO $$ BEGIN EXECUTE {0}; END $$;'.format(alter_sql),
            'GRANT ALL PRIVILEGES ON DATABASE {0} TO {1};'.format(db_ident, role_ident),
            '\\connect {0}'.format(db_ident),
            'GRANT USAGE, CREATE ON SCHEMA public TO {0};'.format(role_ident),
            'GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO {0};'.format(role_ident),
            'GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO {0};'.format(role_ident),
            'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO {0};'.format(
                role_ident
            ),
            'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO {0};'.format(
                role_ident
            ),
            'SELECT current_user;',
            '',
        ]
    )


def _build_mysql_user_sql(*, db_name: str, user_specs: Sequence[tuple]) -> str:
    """Build idempotent SQL for one MySQL database user set."""
    unique_specs: List[tuple] = []
    seen = set()
    for username, password in user_specs:
        key = (str(username), str(password))
        if key in seen:
            continue
        seen.add(key)
        unique_specs.append(key)
    db_ident = _mysql_identifier(db_name)
    lines = ['CREATE DATABASE IF NOT EXISTS {0};'.format(db_ident)]
    for username, password in unique_specs:
        user_literal = _mysql_literal(username)
        password_literal = _mysql_literal(password)
        lines.extend(
            [
                "CREATE USER IF NOT EXISTS '{0}'@'%' IDENTIFIED BY '{1}';".format(
                    user_literal,
                    password_literal,
                ),
                "ALTER USER '{0}'@'%' IDENTIFIED BY '{1}';".format(
                    user_literal,
                    password_literal,
                ),
                "GRANT ALL PRIVILEGES ON {0}.* TO '{1}'@'%';".format(
                    db_ident,
                    user_literal,
                ),
            ]
        )
    lines.append('FLUSH PRIVILEGES;')
    lines.append('')
    return '\n'.join(lines)


def _build_rabbitmq_reconcile_script() -> str:
    """Build one idempotent RabbitMQ reconciliation shell script."""
    return (
        'set -e; '
        'if rabbitmqctl list_users | awk \'{print $1}\' | grep -Fx "$RABBITMQ_DEFAULT_USER" >/dev/null 2>&1; then '
        '  rabbitmqctl change_password "$RABBITMQ_DEFAULT_USER" "$RABBITMQ_DEFAULT_PASS"; '
        'else '
        '  rabbitmqctl add_user "$RABBITMQ_DEFAULT_USER" "$RABBITMQ_DEFAULT_PASS"; '
        'fi; '
        'rabbitmqctl set_user_tags "$RABBITMQ_DEFAULT_USER" administrator; '
        'exec rabbitmqctl set_permissions -p / "$RABBITMQ_DEFAULT_USER" ".*" ".*" ".*"'
    )


def _integration_mysql_user_specs(values: Dict[str, str]) -> List[tuple]:
    """Build integration MySQL user specs from the tools env."""
    primary_user = _require_env_value(values, 'DI_EFFECT_IT_MYSQL_USER')
    primary_password = _require_env_value(values, 'DI_EFFECT_IT_MYSQL_PASSWORD')
    specs = [(primary_user, primary_password)]
    bootstrap_users = str(values.get('DI_EFFECT_IT_MYSQL_BOOTSTRAP_USERS', '') or '').strip()
    for item in bootstrap_users.split(','):
        username = item.strip()
        if username:
            specs.append((username, primary_password))
    return specs


def _datahub_mysql_user_specs(values: Dict[str, str]) -> List[tuple]:
    """Build DataHub MySQL user specs from the tools env."""
    return [
        (
            _require_env_value(values, 'DATAHUB_DB_USER'),
            _require_env_value(values, 'DATAHUB_DB_PASSWORD'),
        ),
        (
            _require_env_value(values, 'DATAHUB_CDC_USER'),
            _require_env_value(values, 'DATAHUB_CDC_PASSWORD'),
        ),
    ]


def _pg_identifier(value: str) -> str:
    """Quote one Postgres identifier."""
    return '"{0}"'.format(str(value).replace('"', '""'))


def _pg_literal(value: str) -> str:
    """Quote one Postgres string literal."""
    return "'{0}'".format(str(value).replace("'", "''"))


def _mysql_identifier(value: str) -> str:
    """Quote one MySQL identifier."""
    return '`{0}`'.format(str(value).replace('`', '``'))


def _mysql_literal(value: str) -> str:
    """Quote one MySQL string literal."""
    return str(value).replace('\\', '\\\\').replace("'", "''")


def _retry(
    label: str,
    operation: Callable[[], int],
    *,
    attempts: int = 30,
    delay_seconds: float = 2.0,
) -> int:
    """Retry one operation until it succeeds or attempts are exhausted."""
    code = 1
    for attempt in range(1, attempts + 1):
        code = operation()
        if code == 0:
            return 0
        if attempt < attempts:
            emit_line(
                '{0}: retry {1}/{2} after transient failure.'.format(label, attempt, attempts)
            )
            time.sleep(delay_seconds)
    return code


def _safe_run(
    command: Sequence[str],
    *,
    cwd: Path,
    input_text: Optional[str] = None,
) -> Dict[str, object]:
    """Run one command and normalize output."""
    result = run_command(
        command,
        cwd=cwd,
        capture_output=True,
        check=False,
        input_text=input_text,
    )
    return {
        'returncode': int(result.returncode),
        'stdout': str(result.stdout or '').strip(),
        'stderr': str(result.stderr or '').strip(),
    }


def _emit_result(
    result: Dict[str, object],
    *,
    success_label: str,
    failure_label: str,
) -> int:
    """Emit one normalized command result and return its code."""
    code = int(result.get('returncode', 1))
    stdout = str(result.get('stdout') or '').strip()
    stderr = str(result.get('stderr') or '').strip()
    if code == 0:
        emit_line(success_label)
        if stdout:
            emit_line(stdout)
        return 0
    emit_line(failure_label)
    if stdout:
        emit_line(stdout)
    if stderr:
        emit_line(stderr)
    return code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
