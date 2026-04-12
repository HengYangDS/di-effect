#!/usr/bin/env python
"""Run OpenSpec MCP smoke inside the tracked agentic Docker runtime."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import json
import shutil
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.pathlib import relative_to_or_none
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.integration.compose import build_compose_base_args
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_tooling.repo.openspec_artifact_defaults import openspec_mcp_smoke_named_report_json
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_REL_PATH

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REPORT_JSON = openspec_mcp_smoke_named_report_json('container')
DEFAULT_SERVICE = 'openspec'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run OpenSpec MCP smoke inside the tracked Docker runtime.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    report_json: str = typer.Option(
        DEFAULT_REPORT_JSON,
        '--report-json',
        help='JSON artifact path for the container smoke report.',
    ),
    service: str = typer.Option(
        DEFAULT_SERVICE,
        '--service',
        help='Compose service that runs the OpenSpec toolchain.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """CLI entrypoint."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        report_json=report_json,
        service=service,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    root = repo_root()
    report = _run_container_smoke(root, service=args.service)
    target = root / args.report_json
    write_json_mapping(target, report, ensure_parent=True)
    emit_line(
        'OpenSpec container MCP smoke: status={0} json={1}'.format(
            'pass' if bool(report.get('ok')) else 'blocked',
            target,
        )
    )
    return 0 if bool(report.get('ok')) else 1


# ============================================================================
# Helpers
# ============================================================================


def _run_container_smoke(root: Path, *, service: str) -> Dict[str, object]:
    """Run the tracked container setup and MCP smoke commands."""
    env_file = resolve_tools_env_file(root)
    compose_file = (root / AGENTIC_COMPOSE_REL_PATH).resolve()
    if shutil.which('docker') is None:
        return _failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=env_file,
            reason='docker executable is not available on PATH',
        )
    if env_file is None:
        return _failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=None,
            reason='tools env file could not be resolved',
        )
    if not compose_file.is_file():
        return _failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=env_file,
            reason='agentic compose file is missing',
        )

    base_args = build_compose_base_args(compose_file, ())
    base_args[2:2] = ['--env-file', str(env_file)]
    up_command = [*base_args, 'up', '-d', '--build', service]
    exec_command = [
        *base_args,
        'exec',
        '-T',
        service,
        'python',
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--servers',
        'openspec',
    ]

    up_result = run_command(up_command, cwd=root, capture_output=True, check=False)
    exec_result = run_command(exec_command, cwd=root, capture_output=True, check=False)
    relative_env_file = relative_to_or_none(env_file, root)
    return {
        'ok': int(up_result.returncode) == 0 and int(exec_result.returncode) == 0,
        'repo_root': root.as_posix(),
        'compose_file': compose_file.relative_to(root).as_posix(),
        'env_file': relative_env_file.as_posix()
        if relative_env_file is not None
        else env_file.as_posix(),
        'service': service,
        'setup': _command_payload(
            up_command, up_result.returncode, up_result.stdout, up_result.stderr
        ),
        'smoke': _command_payload(
            exec_command,
            exec_result.returncode,
            exec_result.stdout,
            exec_result.stderr,
        ),
    }


def _failure_report(
    root: Path,
    *,
    service: str,
    compose_file: Path,
    env_file: Optional[Path],
    reason: str,
) -> Dict[str, object]:
    """Build a blocked report when the container command cannot be attempted."""
    relative_env_file = None if env_file is None else relative_to_or_none(env_file, root)
    return {
        'ok': False,
        'repo_root': root.as_posix(),
        'compose_file': compose_file.relative_to(root).as_posix()
        if compose_file.exists()
        else compose_file.as_posix(),
        'env_file': None
        if env_file is None
        else (
            relative_env_file.as_posix() if relative_env_file is not None else env_file.as_posix()
        ),
        'service': service,
        'reason': reason,
    }


def _command_payload(
    command: List[str],
    returncode: int,
    stdout: str,
    stderr: str,
) -> Dict[str, object]:
    """Return one JSON-friendly command payload."""
    payload: Dict[str, object] = {
        'command': command,
        'exit_code': int(returncode),
        'ok': int(returncode) == 0,
        'stdout': str(stdout or ''),
        'stderr': str(stderr or ''),
    }
    with contextlib.suppress(json.JSONDecodeError):
        payload['stdout_json'] = json.loads(str(stdout or '').strip())
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
