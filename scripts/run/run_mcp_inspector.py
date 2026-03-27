"""Run MCP inspector and contract checks with CI-friendly defaults."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.paths import resolve_repo_root
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Config
# ============================================================================

DEFAULT_TIMEOUT = 20
DEFAULT_INSPECTOR_PACKAGE = '@modelcontextprotocol/inspector'
DEFAULT_INSPECTOR_TIMEOUT = 60

PROFILE_HELP = 'Shared overlay profile (explicit value recommended; resolves aliases via assembly).'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run MCP inspector and contract checks.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root_path: Optional[str] = typer.Option(
        None,
        '--repo-root',
        help='Repository root override.',
    ),
    profile: Optional[str] = typer.Option(
        None,
        '--profile',
        help=PROFILE_HELP,
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path override.',
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip shared MCP overlays while rendering.',
    ),
    python_cmd: str = typer.Option(
        sys.executable,
        '--python',
        help='Python interpreter used for MCP render/doctor/smoke commands.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    strict: bool = typer.Option(
        True,
        '--strict/--no-strict',
        help='Use strict doctor mode.',
    ),
    smoke: bool = typer.Option(
        False,
        '--smoke/--no-smoke',
        help='Run MCP smoke validation against the rendered config.',
    ),
    timeout: int = typer.Option(
        DEFAULT_TIMEOUT,
        '--timeout',
        help='Timeout per server in smoke mode (seconds).',
    ),
    servers: Optional[str] = typer.Option(
        None,
        '--servers',
        help='Comma-separated server names for smoke mode.',
    ),
    inspector: bool = typer.Option(
        True,
        '--inspector/--no-inspector',
        help='Probe MCP inspector package with a non-interactive command.',
    ),
    inspector_package: str = typer.Option(
        DEFAULT_INSPECTOR_PACKAGE,
        '--inspector-package',
        help='Inspector npm package to execute via npx.',
    ),
    inspector_timeout: int = typer.Option(
        DEFAULT_INSPECTOR_TIMEOUT,
        '--inspector-timeout',
        help='Timeout for inspector probe command (seconds).',
    ),
    output_path: Optional[str] = typer.Option(
        None,
        '--output',
        help='Persist rendered MCP config to this path.',
    ),
    keep_rendered: bool = typer.Option(
        False,
        '--keep-rendered',
        help='Keep temporary rendered MCP config file when no --output is set.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run MCP inspector and contract checks.

    Args:
        ctx (typer.Context): Typer context.
        repo_root_path (Optional[str]): Repository root override.
        profile (str): Shared MCP overlay profile.
        shared_config (Optional[str]): Shared MCP config override.
        skip_shared (bool): Skip shared overlay merge.
        python_cmd (str): Python interpreter to invoke MCP CLI commands.
        mcp_python (Optional[str]): Explicit MCP python interpreter.
        ensure_venv_flag (bool): Create MCP venv when missing.
        strict (bool): Whether to run doctor in strict mode.
        smoke (bool): Whether to run smoke checks.
        timeout (int): Timeout per server for smoke mode.
        servers (Optional[str]): Optional server filters for smoke mode.
        inspector (bool): Whether to run inspector availability probe.
        inspector_package (str): Inspector npm package spec.
        inspector_timeout (int): Timeout for inspector probe (seconds).
        output_path (Optional[str]): Rendered MCP config path override.
        keep_rendered (bool): Keep temporary rendered config file.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(
        repo_root_path=repo_root_path,
        profile=profile,
        shared_config=shared_config,
        skip_shared=skip_shared,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        strict=strict,
        smoke=smoke,
        timeout=timeout,
        servers=servers,
        inspector=inspector,
        inspector_package=inspector_package,
        inspector_timeout=inspector_timeout,
        output_path=output_path,
        keep_rendered=keep_rendered,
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
    """Execute the inspector and contract workflow."""
    root = resolve_repo_root(args.repo_root_path)
    args.profile = _resolve_profile(args.profile, root=root)
    rendered_path, cleanup = _resolve_render_path(root, args.output_path, args.keep_rendered)
    try:
        render_code = _render_mcp_config(args, root, rendered_path)
        if render_code != 0:
            return render_code

        issues = _validate_rendered_contract(rendered_path)
        if issues:
            emit_line('MCP config contract validation failed:')
            for issue in issues:
                emit_line(f'- {issue}')
            return 1

        doctor_code = _run_doctor(args, root)
        if doctor_code != 0:
            return doctor_code

        if args.smoke:
            smoke_code = _run_smoke(args, root, rendered_path)
            if smoke_code != 0:
                return smoke_code

        if args.inspector:
            inspector_code = _run_inspector_probe(args, root)
            if inspector_code != 0:
                return inspector_code

        emit_line('MCP inspector contract checks passed.')
        if cleanup:
            emit_line('Rendered MCP config validated (temporary file removed).')
        else:
            emit_line('Rendered MCP config:', str(rendered_path))
        return 0
    finally:
        if cleanup and rendered_path.exists():
            rendered_path.unlink()


def _resolve_profile(raw_profile: Optional[str], *, root: Path) -> str:
    """Resolve profile via assembly SSOT and fail fast for invalid config/profile."""
    try:
        assembly = load_mcp_assembly(root=root)
        return assembly.canonical_profile(raw_profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc


def _resolve_render_path(root: Path, output_path: Optional[str], keep_rendered: bool) -> tuple:
    """Resolve rendered config output path and cleanup behavior."""
    if output_path:
        return (Path(output_path).expanduser().resolve(), False)
    temp_dir = (root / 'var' / 'tools' / 'mcp').resolve()
    temp_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix='mcp-inspector-',
        suffix='.json',
        delete=False,
        dir=str(temp_dir),
    ) as handle:
        temp_path = Path(handle.name).resolve()
    return (temp_path, not keep_rendered)


def _render_mcp_config(args: SimpleNamespace, root: Path, rendered_path: Path) -> int:
    """Render MCP config to a concrete file path."""
    command = [
        args.python_cmd,
        '-m',
        'di_effect_tooling.mcp',
        'render',
        '--repo-root',
        str(root),
        '--profile',
        args.profile,
        '--output',
        str(rendered_path),
    ]
    if args.mcp_python:
        command.extend(['--mcp-python', args.mcp_python])
    if args.ensure_venv_flag:
        command.append('--ensure-venv')
    if args.shared_config:
        command.extend(['--shared-config', args.shared_config])
    if args.skip_shared:
        command.append('--skip-shared')
    result = run_command(command, cwd=root, capture_output=True)
    if result.returncode == 0:
        return 0
    emit_line('MCP render failed:')
    _emit_result_output(result.stdout, result.stderr)
    return result.returncode


def _run_doctor(args: SimpleNamespace, root: Path) -> int:
    """Run MCP doctor with selected strictness."""
    command = [
        args.python_cmd,
        '-m',
        'di_effect_tooling.mcp',
        'doctor',
        '--repo-root',
        str(root),
        '--profile',
        args.profile,
    ]
    if args.strict:
        command.append('--strict')
    if args.mcp_python:
        command.extend(['--mcp-python', args.mcp_python])
    if args.ensure_venv_flag:
        command.append('--ensure-venv')
    if args.shared_config:
        command.extend(['--shared-config', args.shared_config])
    if args.skip_shared:
        command.append('--skip-shared')
    result = run_command(command, cwd=root)
    return result.returncode


def _run_smoke(args: SimpleNamespace, root: Path, rendered_path: Path) -> int:
    """Run MCP smoke checks using the rendered config."""
    command = [
        args.python_cmd,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--repo-root',
        str(root),
        '--mcp-config',
        str(rendered_path),
        '--timeout',
        str(args.timeout),
    ]
    if args.mcp_python:
        command.extend(['--mcp-python', args.mcp_python])
    if args.ensure_venv_flag:
        command.append('--ensure-venv')
    if args.servers:
        command.extend(['--servers', args.servers])
    result = run_command(command, cwd=root)
    return result.returncode


def _run_inspector_probe(args: SimpleNamespace, root: Path) -> int:
    """Run a non-interactive inspector probe command."""
    try:
        command = list(
            resolve_npx_command(
                args.inspector_package,
                install_hint='Install Node.js/npm so npx is available on PATH.',
            )
        )
    except SystemExit:
        return 1
    command.append('--help')
    try:
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            timeout=float(args.inspector_timeout),
        )
    except OSError as exc:
        emit_line(f'MCP inspector probe failed: {exc}')
        return 1
    if result.returncode == 0:
        return 0
    emit_line('MCP inspector probe failed:')
    _emit_result_output(result.stdout, result.stderr)
    return result.returncode


def _validate_rendered_contract(path: Path) -> List[str]:
    """Validate the rendered MCP contract structure."""
    issues: List[str] = []
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return [f'Unable to parse rendered config {path}: {exc}']
    if not isinstance(payload, dict):
        return ['Rendered MCP config must be a JSON object.']
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return ['Rendered MCP config is missing object field "mcpServers".']
    if not servers:
        return ['Rendered MCP config contains no MCP servers.']
    for name, raw in sorted(servers.items()):
        if not isinstance(raw, dict):
            issues.append(f'mcpServers.{name} must be an object.')
            continue
        has_command = isinstance(raw.get('command'), str) and bool(str(raw.get('command')).strip())
        has_url = isinstance(raw.get('url'), str) and bool(str(raw.get('url')).strip())
        if not has_command and not has_url:
            issues.append(f'mcpServers.{name} must define a non-empty "command" or "url".')
        args_value = raw.get('args')
        if args_value is not None and not _is_str_list(args_value):
            issues.append(f'mcpServers.{name}.args must be a list of strings when present.')
        env_value = raw.get('env')
        if env_value is not None and not _is_str_mapping(env_value):
            issues.append(f'mcpServers.{name}.env must be an object with string values.')
        url_value = raw.get('url')
        if isinstance(url_value, str) and '<your-gitlab-host>' in url_value:
            issues.append(f'mcpServers.{name}.url still contains placeholder <your-gitlab-host>.')
    return issues


def _is_str_list(value: object) -> bool:
    """Return True when value is a list of strings."""
    if not isinstance(value, list):
        return False
    return all(isinstance(item, str) for item in value)


def _is_str_mapping(value: object) -> bool:
    """Return True when value is a string-to-string mapping."""
    if not isinstance(value, dict):
        return False
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, str):
            return False
    return True


def _emit_result_output(stdout: str, stderr: str) -> None:
    """Emit subprocess output in a compact form."""
    if stdout and stdout.strip():
        emit_line(stdout.strip())
    if stderr and stderr.strip():
        emit_line(stderr.strip())


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    raise SystemExit(main())
