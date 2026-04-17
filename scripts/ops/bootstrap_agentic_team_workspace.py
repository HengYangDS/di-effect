"""Bootstrap local agentic team workspace (provider-aware MCP + role templates)."""

# ============================================================================
# Imports
# ============================================================================

import os
import socket
import sys
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.jetbrains_paths import resolve_jetbrains_data_roots
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import YOUTRACK_COMPOSE_REL_PATH
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config
from di_effect_tooling.work_tracking.provider import resolve_work_provider_status
from di_effect_tooling.work_tracking.runtime_probe import render_work_provider_runtime_probe_summary
from di_effect_tooling.work_tracking.runtime_probe import resolve_work_provider_runtime_probe
from scripts.ops.bootstrap_agentic_team_workspace_role_matrix import _write_role_matrix

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_COMPOSE_FILE = YOUTRACK_COMPOSE_REL_PATH
DEFAULT_ROLE_MATRIX_TEMPLATE = Path('.config/tooling/agents/team/role-matrix.template.json')
DEFAULT_ROLE_MATRIX_OUTPUT = Path('team/role-matrix.json')
DEFAULT_SKILL_LIST_FILE = Path('.config/requirements/skills.curated.txt')
DEFAULT_CURATED_SKILLS = (
    'linear',
    'gh-address-comments',
    'gh-fix-ci',
    'notion-knowledge-capture',
    'notion-spec-to-implementation',
    'security-best-practices',
)
DEFAULT_WORK_TRACKING_HOST = 'localhost'
DEFAULT_WORK_TRACKING_WAIT_SECONDS = 180

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Bootstrap local agentic team workspace with provider-aware MCP + role templates.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root override (defaults to auto-detected).',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Env file used by docker compose and MCP placeholders.',
    ),
    compose_file: str = typer.Option(
        str(DEFAULT_COMPOSE_FILE),
        '--compose-file',
        help='Work-tracking docker compose file path (provider=youtrack).',
    ),
    work_provider: Optional[str] = typer.Option(
        None,
        '--work-provider',
        help='Work-tracking provider override (gitlab, youtrack, control_plane).',
    ),
    mcp_profile: Optional[str] = typer.Option(
        None,
        '--mcp-profile',
        help=(
            'MCP profile to install and validate (required; explicit CLI/config only). '
            'Use agentic-memory for control_plane, agentic-team-gitlab for gitlab, '
            'or agentic-team for compatibility youtrack.'
        ),
    ),
    start_work_tracking: bool = typer.Option(
        True,
        '--start-work-tracking/--skip-work-tracking',
        help='Start local work-tracking service for provider=youtrack.',
    ),
    wait_for_work_tracking: bool = typer.Option(
        True,
        '--wait-work-tracking/--no-wait-work-tracking',
        help='Wait for provider work-tracking service after docker up.',
    ),
    work_tracking_wait_seconds: int = typer.Option(
        DEFAULT_WORK_TRACKING_WAIT_SECONDS,
        '--work-tracking-wait-seconds',
        help='Wait timeout in seconds for provider work-tracking reachability.',
    ),
    require_work_provider_ready: bool = typer.Option(
        True,
        '--require-work-provider-ready/--allow-work-provider-unready',
        help='Require provider environment readiness before continuing bootstrap.',
    ),
    require_work_provider_runtime: bool = typer.Option(
        True,
        '--require-work-provider-runtime/--allow-work-provider-runtime-down',
        help='Require local work-tracking runtime reachability before MCP bootstrap continues.',
    ),
    enforce_single_master_lock: bool = typer.Option(
        True,
        '--enforce-single-master-lock/--allow-non-master-provider',
        help='Enforce single-master control-plane lock for the selected provider.',
    ),
    allow_adapter_work_provider: bool = typer.Option(
        False,
        '--allow-adapter-work-provider/--disallow-adapter-work-provider',
        help='Allow adapter-only providers in non-authoritative bootstrap modes.',
    ),
    run_provider_contract_gate: bool = typer.Option(
        True,
        '--run-provider-contract-gate/--skip-provider-contract-gate',
        help='Run provider guard and provider/adapter contract checks before bootstrap.',
    ),
    install_mcp: bool = typer.Option(
        True,
        '--install-mcp/--skip-install-mcp',
        help='Install MCP config for the selected profile.',
    ),
    sync_repo_local_mcp: bool = typer.Option(
        True,
        '--sync-repo-local-mcp/--skip-repo-local-mcp',
        help='Sync repo-local AI MCP config for the selected profile.',
    ),
    run_mcp_gates: bool = typer.Option(
        True,
        '--run-mcp-gates/--skip-mcp-gates',
        help='Run MCP gate checks for plan/edit/validate/release stages.',
    ),
    write_role_matrix: bool = typer.Option(
        True,
        '--write-role-matrix/--skip-role-matrix',
        help='Write runtime role matrix to the agents runtime team directory.',
    ),
    role_matrix_template: str = typer.Option(
        str(DEFAULT_ROLE_MATRIX_TEMPLATE),
        '--role-matrix-template',
        help='Role matrix template JSON path.',
    ),
    role_matrix_output: str = typer.Option(
        str(DEFAULT_ROLE_MATRIX_OUTPUT),
        '--role-matrix-output',
        help='Role matrix output JSON path.',
    ),
    install_curated_skills: bool = typer.Option(
        False,
        '--install-curated-skills/--skip-curated-skills',
        help='Install curated skills from openai/skills.',
    ),
    curated_skills: str = typer.Option(
        '',
        '--curated-skills',
        help='Comma-separated curated skill names. Empty uses default skill list file/fallback set.',
    ),
    curated_skill_list_file: str = typer.Option(
        str(DEFAULT_SKILL_LIST_FILE),
        '--curated-skill-list-file',
        help='Optional text file with one skill name per line.',
    ),
    skill_installer_script: str = typer.Option(
        '',
        '--skill-installer-script',
        help='Path to install-skill-from-github.py (auto-discovered when omitted).',
    ),
    skills_dest: str = typer.Option(
        '',
        '--skills-dest',
        help='Optional destination directory for installed skills.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Print planned commands without executing them.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run workspace bootstrap steps."""
    args = prepare_cli_args(
        ctx,
        repo_root_path=repo_root_path,
        env_file=env_file,
        compose_file=compose_file,
        work_provider=work_provider,
        mcp_profile=mcp_profile,
        start_work_tracking=start_work_tracking,
        wait_for_work_tracking=wait_for_work_tracking,
        work_tracking_wait_seconds=work_tracking_wait_seconds,
        require_work_provider_ready=require_work_provider_ready,
        require_work_provider_runtime=require_work_provider_runtime,
        enforce_single_master_lock=enforce_single_master_lock,
        allow_adapter_work_provider=allow_adapter_work_provider,
        run_provider_contract_gate=run_provider_contract_gate,
        install_mcp=install_mcp,
        sync_repo_local_mcp=sync_repo_local_mcp,
        run_mcp_gates=run_mcp_gates,
        write_role_matrix=write_role_matrix,
        role_matrix_template=role_matrix_template,
        role_matrix_output=role_matrix_output,
        install_curated_skills=install_curated_skills,
        curated_skills=curated_skills,
        curated_skill_list_file=curated_skill_list_file,
        skill_installer_script=skill_installer_script,
        skills_dest=skills_dest,
        dry_run=dry_run,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    repo_root_path = args.repo_root_path
    env_file = args.env_file
    compose_file = args.compose_file
    work_provider = args.work_provider
    mcp_profile = args.mcp_profile
    start_work_tracking = args.start_work_tracking
    wait_for_work_tracking = args.wait_for_work_tracking
    work_tracking_wait_seconds = args.work_tracking_wait_seconds
    require_work_provider_ready = args.require_work_provider_ready
    require_work_provider_runtime = args.require_work_provider_runtime
    enforce_single_master_lock = args.enforce_single_master_lock
    allow_adapter_work_provider = args.allow_adapter_work_provider
    run_provider_contract_gate = args.run_provider_contract_gate
    install_mcp = args.install_mcp
    sync_repo_local_mcp = args.sync_repo_local_mcp
    run_mcp_gates = args.run_mcp_gates
    write_role_matrix = args.write_role_matrix
    role_matrix_template = args.role_matrix_template
    role_matrix_output = args.role_matrix_output
    install_curated_skills = args.install_curated_skills
    curated_skills = args.curated_skills
    curated_skill_list_file = args.curated_skill_list_file
    skill_installer_script = args.skill_installer_script
    skills_dest = args.skills_dest
    dry_run = args.dry_run

    root = _resolve_repo_root(repo_root_path)
    emit_line(f'Repository root: {root}')
    env_file_path = resolve_tools_env_cli_file(root, env_file)
    compose_path = _resolve_relative_path(root, compose_file)
    role_matrix_template_path = _resolve_relative_path(root, role_matrix_template)
    role_matrix_output_path = _resolve_role_matrix_output_path(root, role_matrix_output)
    curated_skill_list_path = _resolve_relative_path(root, curated_skill_list_file)
    env_values = (
        load_env_file(env_file_path) if env_file_path is not None and env_file_path.exists() else {}
    )
    _apply_resolved_youtrack_env(env_values, source_env=os.environ)
    provider_environ = dict(os.environ)
    provider_environ.update(env_values)
    _apply_resolved_youtrack_env(provider_environ, source_env=provider_environ)
    resolved_mcp_profile = _resolve_mcp_profile(mcp_profile, root=root)
    provider_status = resolve_work_provider_status(work_provider, environ=provider_environ)
    resolved_work_provider = str(provider_status['provider'])
    resolved_work_server = _resolve_work_tracking_server(resolved_work_provider)
    missing_env = _string_list(provider_status.get('missing_env'))
    emit_line(
        'Work provider: {0} (ready={1})'.format(
            resolved_work_provider,
            'yes' if bool(provider_status.get('ready')) else 'no',
        )
    )
    if missing_env:
        emit_line('Missing provider env: {0}'.format(', '.join(missing_env)))
    if require_work_provider_ready and missing_env and not dry_run:
        emit_line('Provider readiness requirement failed.')
        return 1
    if run_provider_contract_gate:
        provider_guard = _build_work_provider_guard_command(
            provider=resolved_work_provider,
            mcp_profile=resolved_mcp_profile,
            require_ready=require_work_provider_ready,
            enforce_single_master_lock=enforce_single_master_lock,
            allow_adapter_work_provider=allow_adapter_work_provider,
        )
        if (
            _run_step(
                label='work_provider_guard',
                command=provider_guard,
                cwd=root,
                dry_run=dry_run,
                env_overrides=provider_environ,
            )
            != 0
        ):
            return 1
        if (
            _run_step(
                label='work_provider_contract',
                command=_build_work_provider_contract_command(),
                cwd=root,
                dry_run=dry_run,
            )
            != 0
        ):
            return 1

    if start_work_tracking:
        if resolved_work_provider == 'youtrack':
            if not _check_executable('docker'):
                return 1
            if not compose_path.exists():
                emit_line(f'Compose file not found: {compose_path}')
                return 1
            compose_up = _build_compose_command(
                env_file_path=env_file_path
                if env_file_path is not None and env_file_path.exists()
                else None,
                compose_path=compose_path,
                subcommand=('up', '-d'),
            )
            if (
                _run_step(
                    label='work_tracking_up',
                    command=compose_up,
                    cwd=root,
                    dry_run=dry_run,
                )
                != 0
            ):
                return 1

            if wait_for_work_tracking and not dry_run:
                host = _resolve_work_tracking_host(resolved_work_provider, env_values)
                port = _resolve_work_tracking_port(resolved_work_provider, env_values)
                emit_line(
                    'Waiting for work-tracking service on {0}:{1} ({2}s)...'.format(
                        host,
                        port,
                        work_tracking_wait_seconds,
                    )
                )
                if not _wait_for_port(
                    host,
                    port,
                    work_tracking_wait_seconds,
                ):
                    emit_line('Work-tracking service did not become reachable before timeout.')
                    return 1
                emit_line('Work-tracking service is reachable.')
        else:
            emit_line(
                'Skipping local work-tracking startup for provider={0}.'.format(
                    resolved_work_provider
                )
            )

    if require_work_provider_runtime and not dry_run:
        runtime_probe = resolve_work_provider_runtime_probe(
            resolved_work_provider,
            environ=provider_environ,
            timeout_seconds=1.0,
        )
        if bool(runtime_probe.get('runtime_checked')) or bool(
            runtime_probe.get('runtime_endpoint')
        ):
            emit_line(
                'Work provider runtime: {0}'.format(
                    render_work_provider_runtime_probe_summary(runtime_probe)
                )
            )
        if not bool(runtime_probe.get('runtime_ready', True)):
            emit_line('Work provider runtime requirement failed.')
            return 1

    if install_mcp:
        mcp_install = [
            sys.executable,
            '-m',
            'di_effect_tooling.mcp',
            'install',
            '--profile',
            resolved_mcp_profile,
            '--pycharm-servers',
            'all',
        ]
        if (
            _run_step(
                label='mcp_install',
                command=mcp_install,
                cwd=root,
                dry_run=dry_run,
                env_overrides=provider_environ,
            )
            != 0
        ):
            return 1

    if sync_repo_local_mcp:
        repo_local_mcp_sync = [
            sys.executable,
            '-m',
            'scripts.sync.sync_local_mcp_config',
            '--profile',
            resolved_mcp_profile,
        ]
        if (
            _run_step(
                label='mcp_local_sync',
                command=repo_local_mcp_sync,
                cwd=root,
                dry_run=dry_run,
                env_overrides=provider_environ,
            )
            != 0
        ):
            return 1

    if run_mcp_gates:
        for stage in ('plan', 'edit', 'validate', 'release'):
            gate_cmd = [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'gate',
                '--profile',
                resolved_mcp_profile,
                '--stage',
                stage,
                '--strict',
                '--json',
            ]
            if (
                _run_step(
                    label=f'mcp_gate_{stage}',
                    command=gate_cmd,
                    cwd=root,
                    dry_run=dry_run,
                    env_overrides=provider_environ,
                )
                != 0
            ):
                return 1

    if write_role_matrix and not _write_role_matrix(
        template_path=role_matrix_template_path,
        output_path=role_matrix_output_path,
        work_provider=resolved_work_provider,
        work_server=resolved_work_server,
        dry_run=dry_run,
    ):
        return 1

    if install_curated_skills:
        skills = _resolve_curated_skills(
            csv_value=curated_skills,
            list_file=curated_skill_list_path,
        )
        installer = _resolve_skill_installer_script(skill_installer_script)
        if installer is None:
            emit_line(
                'Could not locate install-skill-from-github.py. '
                'Provide --skill-installer-script or set DI_EFFECT_SKILL_INSTALLER_SCRIPT.'
            )
            return 1
        target_root = _resolve_skill_install_root(installer, skills_dest.strip() or None)
        for skill_name in skills:
            if target_root is not None and (target_root / skill_name).exists():
                emit_line(f'[install_curated_skill_{skill_name}] already installed; skipping.')
                continue
            install_cmd = _build_curated_skill_install_command(
                installer_script=installer,
                skill_names=[skill_name],
                skills_dest=skills_dest.strip() or None,
            )
            if (
                _run_step(
                    label=f'install_curated_skill_{skill_name}',
                    command=install_cmd,
                    cwd=root,
                    dry_run=dry_run,
                )
                != 0
            ):
                return 1
        emit_line('Curated skills installation requested. Restart Codex to pick up new skills.')

    emit_line('Agentic team workspace bootstrap completed.')
    emit_line(_build_provider_next_step_hint(resolved_work_provider))
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_relative_path(root: Path, raw_path: str) -> Path:
    """Resolve repo-relative paths while preserving absolute paths."""
    path = Path(raw_path).expanduser()
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _resolve_role_matrix_output_path(root: Path, raw_path: str) -> Path:
    """Resolve the role-matrix output path with runtime-root semantics for the default target."""
    token = str(raw_path or '').strip()
    default_token = str(DEFAULT_ROLE_MATRIX_OUTPUT)
    if not token or token == default_token:
        runtime_dir = cast(Path, resolve_agents_runtime_dir(root=root, current_root=root))
        return runtime_dir / 'team' / 'role-matrix.json'
    return _resolve_relative_path(root, token)


def _build_work_provider_guard_command(  # noqa: PLR0913
    *,
    provider: str,
    mcp_profile: str,
    require_ready: bool,
    enforce_single_master_lock: bool,
    allow_adapter_work_provider: bool,
) -> List[str]:
    """Build provider guard command for bootstrap preflight."""
    command = [
        sys.executable,
        'scripts/run/run_work_tracking_provider.py',
        '--provider',
        provider,
        '--mcp-profile',
        mcp_profile,
        '--json-output',
    ]
    if require_ready:
        command.append('--require-ready')
    if enforce_single_master_lock:
        command.append('--enforce-single-master')
    else:
        command.append('--allow-non-master')
    if allow_adapter_work_provider:
        command.append('--allow-adapter-mode')
    else:
        command.append('--disallow-adapter-mode')
    return command


def _build_work_provider_contract_command() -> List[str]:
    """Build provider contract completeness command."""
    return [
        sys.executable,
        '-m',
        'scripts.checks.check_work_tracking_provider_contract',
    ]


def _resolve_repo_root(raw_path: Optional[str]) -> Path:
    """Resolve repository root from optional override."""
    if raw_path:
        return Path(raw_path).expanduser().resolve()
    return Path(repo_root()).resolve()


def _resolve_mcp_profile(raw_profile: Optional[str], *, root: Path) -> str:
    """Resolve explicit MCP profile from assembly and fail fast on missing values."""
    candidate = str(raw_profile or '').strip()
    if not candidate:
        raise typer.BadParameter(
            '--mcp-profile is required; no implicit default mapping is allowed.'
        )
    try:
        assembly = load_mcp_assembly(root=root)
        return cast(str, assembly.canonical_profile(candidate))
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _check_executable(name: str) -> bool:
    """Return whether an executable exists; emit a diagnostic when missing."""
    if find_executable(name):
        return True
    emit_line(f'Required executable is not available: {name}')
    return False


def _build_compose_command(
    *,
    env_file_path: Optional[Path],
    compose_path: Path,
    subcommand: Sequence[str],
) -> List[str]:
    """Build a docker compose command with optional env-file."""
    command = ['docker', 'compose']
    if env_file_path is not None:
        command.extend(['--env-file', str(env_file_path)])
    command.extend(['-f', str(compose_path)])
    command.extend(list(subcommand))
    return command


def _run_step(
    *,
    label: str,
    command: Sequence[str],
    cwd: Path,
    dry_run: bool,
    env_overrides: Optional[Dict[str, str]] = None,
) -> int:
    """Run one bootstrap step and emit compact diagnostics."""
    printable = ' '.join(command)
    emit_line(f'[{label}] {printable}')
    if dry_run:
        return 0
    command_env = apply_pythonpath(root=cwd)
    if env_overrides:
        command_env.update(env_overrides)
    result = run_command(
        command,
        cwd=cwd,
        env=command_env,
        capture_output=True,
        check=False,
    )
    stdout = (result.stdout or '').strip()
    stderr = (result.stderr or '').strip()
    if result.returncode != 0:
        if stdout:
            emit_line(stdout)
        if stderr:
            emit_line(stderr)
        emit_line(f'[{label}] failed with exit code {result.returncode}.')
    return int(result.returncode)


def _resolve_work_tracking_server(provider: str) -> str:
    """Resolve MCP server token for the active provider."""
    token = provider.strip().lower()
    if token == 'control_plane':
        return ''
    if token in ('gitlab', 'youtrack'):
        return token
    return ''


def _string_list(value: object) -> List[str]:
    """Normalize one object to a list of non-empty strings."""
    if not isinstance(value, (list, tuple, set)):
        return []
    items: List[str] = []
    for item in value:
        token = str(item).strip()
        if token:
            items.append(token)
    return items


def _apply_resolved_youtrack_env(
    env_values: Dict[str, str], *, source_env: Mapping[str, str]
) -> None:
    """Apply canonical YouTrack env values without introducing empty synthetic keys."""
    resolved = resolve_youtrack_env_config(
        env_values,
        source_env=source_env,
        merge_source_env=False,
    ).to_env()
    for key, value in resolved.items():
        normalized_key = str(key)
        normalized_value = str(value or '')
        if normalized_value or normalized_key in env_values:
            env_values[normalized_key] = normalized_value


def _resolve_work_tracking_port(provider: str, env_values: Dict[str, str]) -> int:
    """Resolve work-tracking host port from env values with safe fallback."""
    if provider.strip().lower() != 'youtrack':
        return 0
    config = resolve_youtrack_env_config(env_values)
    return int(config.runtime_port or 0)


def _resolve_work_tracking_host(provider: str, env_values: Dict[str, str]) -> str:
    """Resolve work-tracking host from MCP URL when present."""
    if provider.strip().lower() != 'youtrack':
        return ''
    config = resolve_youtrack_env_config(env_values)
    return str(config.runtime_host or DEFAULT_WORK_TRACKING_HOST)


def _wait_for_port(host: str, port: int, timeout_seconds: int) -> bool:
    """Wait until TCP port becomes reachable or timeout expires."""
    deadline = time.time() + float(max(timeout_seconds, 1))
    while time.time() < deadline:
        try:
            with socket.create_connection((host, int(port)), timeout=1.0):
                return True
        except OSError:
            pass
        time.sleep(1.0)
    return False


def _build_provider_next_step_hint(provider: str) -> str:
    """Render provider-specific next-step guidance after bootstrap completes."""
    if provider == 'youtrack':
        return (
            'Next: run "just mcp-local-smoke servers=youtrack". If auth redirects to '
            'localhost:8080, reset or migrate '
            'var/tools/youtrack/{conf,data} before retrying.'
        )
    if provider == 'gitlab':
        return (
            'Next: ensure bootstrap used --mcp-profile agentic-team-gitlab and set '
            'DI_EFFECT_GITLAB_URL, DI_EFFECT_GITLAB_TOKEN, and '
            'DI_EFFECT_GITLAB_PROJECT_ID, then run '
            '"just mcp-local-smoke servers=gitlab".'
        )
    return 'Next: verify control-plane local state and run "just mcp-local-smoke".'


def _read_skill_names_from_file(path: Path) -> List[str]:
    """Read curated skill names from text file."""
    if not path.exists():
        return []
    return _normalize_skill_name_rows(read_lines(path, encoding='utf-8'), allow_comments=True)


def _parse_csv_skills(value: str) -> List[str]:
    """Parse comma-separated skill names."""
    return _normalize_skill_name_rows(value.split(','), allow_comments=False)


def _normalize_skill_name_rows(rows: Sequence[str], *, allow_comments: bool) -> List[str]:
    """Normalize candidate skill-name rows by trimming and filtering empties/comments."""
    names: List[str] = []
    for raw in rows:
        candidate = str(raw or '').strip()
        if not candidate:
            continue
        if allow_comments and candidate.startswith('#'):
            continue
        names.append(candidate)
    return names


def _resolve_curated_skills(*, csv_value: str, list_file: Path) -> List[str]:
    """Resolve curated skill list from CLI override, file, or fallback defaults."""
    from_csv = _parse_csv_skills(csv_value)
    if from_csv:
        return from_csv
    from_file = _read_skill_names_from_file(list_file)
    if from_file:
        return from_file
    return list(DEFAULT_CURATED_SKILLS)


def _resolve_skill_installer_script(raw_override: str) -> Optional[Path]:
    """Resolve install-skill-from-github.py path."""
    override = raw_override.strip()
    if override:
        path = Path(override).expanduser().resolve()
        return path if path.exists() else None

    env_override = os.environ.get('DI_EFFECT_SKILL_INSTALLER_SCRIPT', '').strip()
    if env_override:
        path = Path(env_override).expanduser().resolve()
        if path.exists():
            return path

    pattern = '*/aia/codex/skills/.system/skill-installer/scripts/install-skill-from-github.py'
    candidates: List[Path] = []
    for base in _jetbrains_data_roots():
        candidates.extend(path.resolve() for path in base.glob(pattern) if path.exists())
    if not candidates:
        return None
    candidates.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return candidates[0]


def _jetbrains_data_roots() -> List[Path]:
    """Return existing JetBrains data roots across supported host platforms."""
    return list(resolve_jetbrains_data_roots(env=os.environ, home=Path.home()))


def _build_curated_skill_install_command(
    *,
    installer_script: Path,
    skill_names: Sequence[str],
    skills_dest: Optional[str],
) -> List[str]:
    """Build command for installing curated skills from openai/skills."""
    command = [
        sys.executable,
        str(installer_script),
        '--repo',
        'openai/skills',
    ]
    for name in skill_names:
        command.extend(['--path', f'skills/.curated/{name}'])
    if skills_dest:
        command.extend(['--dest', skills_dest])
    return command


def _resolve_skill_install_root(
    installer_script: Path, skills_dest: Optional[str]
) -> Optional[Path]:
    """Resolve destination root used by skill installer."""
    if skills_dest:
        return Path(skills_dest).expanduser().resolve()
    if len(installer_script.parents) < 4:
        return None
    skills_root = installer_script.parents[3]
    return skills_root.resolve() if skills_root.exists() else None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return cast(int, run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
