"""Install and validate MCP configs for Junie + AI Assistant."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import repo_root as resolve_repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    repo_root=None,
    python_cmd=sys.executable,
    mcp_python=None,
    clients=None,
    skip_install=False,
    skip_smoke=False,
    skip_pycharm=False,
    skip_ai=False,
    skip_venv=False,
    skip_shared=False,
    shared_config=None,
    pycharm_config_root=None,
    pycharm_servers=None,
    junie_config=None,
    ai_config=None,
    ensure_venv=False,
    servers='',
    timeout=20,
    mcp_config='',
    smoke_ai=True,
    smoke_junie=True,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Install and validate MCP configs for Junie + AI Assistant.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    repo_root: Optional[str] = typer.Option(
        _DEFAULTS.repo_root,
        '--repo-root',
        help='Repository root override.',
    ),
    python_cmd: str = typer.Option(
        _DEFAULTS.python_cmd,
        '--python',
        help='Python interpreter for MCP venv creation.',
    ),
    mcp_python: Optional[str] = typer.Option(
        _DEFAULTS.mcp_python,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    clients: Optional[str] = typer.Option(
        _DEFAULTS.clients,
        '--clients',
        help='Comma-separated client list (ai,junie). Defaults to all.',
    ),
    skip_install: bool = typer.Option(
        _DEFAULTS.skip_install,
        '--skip-install',
        help='Skip MCP install step.',
    ),
    skip_smoke: bool = typer.Option(
        _DEFAULTS.skip_smoke,
        '--skip-smoke',
        help='Skip MCP smoke checks.',
    ),
    skip_pycharm: bool = typer.Option(
        _DEFAULTS.skip_pycharm,
        '--skip-pycharm',
        help='Skip updating PyCharm MCP settings.',
    ),
    skip_ai: bool = typer.Option(
        _DEFAULTS.skip_ai,
        '--skip-ai',
        help='Skip updating AI Assistant MCP config.',
    ),
    skip_venv: bool = typer.Option(
        _DEFAULTS.skip_venv,
        '--skip-venv',
        help='Skip creating the MCP venv.',
    ),
    skip_shared: bool = typer.Option(
        _DEFAULTS.skip_shared,
        '--skip-shared',
        help='Skip merging the shared MCP overlay.',
    ),
    shared_config: Optional[str] = typer.Option(
        _DEFAULTS.shared_config,
        '--shared-config',
        help='Shared MCP config overlay path override.',
    ),
    pycharm_config_root: Optional[str] = typer.Option(
        _DEFAULTS.pycharm_config_root,
        '--pycharm-config-root',
        help='PyCharm config root override.',
    ),
    pycharm_servers: Optional[str] = typer.Option(
        _DEFAULTS.pycharm_servers,
        '--pycharm-servers',
        help='Comma-separated server names to enable or "all".',
    ),
    junie_config: Optional[str] = typer.Option(
        _DEFAULTS.junie_config,
        '--junie-config',
        help='Junie MCP config path override.',
    ),
    ai_config: Optional[str] = typer.Option(
        _DEFAULTS.ai_config,
        '--ai-config',
        help='AI Assistant MCP config path override.',
    ),
    ensure_venv: bool = typer.Option(
        _DEFAULTS.ensure_venv,
        '--ensure-venv',
        help='Create MCP venv when missing before smoke.',
    ),
    servers: str = typer.Option(
        _DEFAULTS.servers,
        '--servers',
        help='Comma-separated server names to smoke test.',
    ),
    timeout: int = typer.Option(
        _DEFAULTS.timeout,
        '--timeout',
        help='Timeout per server (seconds) for smoke.',
    ),
    mcp_config: str = typer.Option(
        _DEFAULTS.mcp_config,
        '--mcp-config',
        help='Smoke test a specific MCP config path.',
    ),
    smoke_ai: bool = typer.Option(
        _DEFAULTS.smoke_ai,
        '--smoke-ai/--no-smoke-ai',
        help='Enable/disable AI Assistant smoke test.',
    ),
    smoke_junie: bool = typer.Option(
        _DEFAULTS.smoke_junie,
        '--smoke-junie/--no-smoke-junie',
        help='Enable/disable Junie smoke test.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Install MCP configs and optionally run smoke checks."""
    args = SimpleNamespace(
        repo_root=repo_root,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        clients=clients,
        skip_install=skip_install,
        skip_smoke=skip_smoke,
        skip_pycharm=skip_pycharm,
        skip_ai=skip_ai,
        skip_venv=skip_venv,
        skip_shared=skip_shared,
        shared_config=shared_config,
        pycharm_config_root=pycharm_config_root,
        pycharm_servers=pycharm_servers,
        junie_config=junie_config,
        ai_config=ai_config,
        ensure_venv=ensure_venv,
        servers=servers,
        timeout=timeout,
        mcp_config=mcp_config,
        smoke_ai=smoke_ai,
        smoke_junie=smoke_junie,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)

    root = Path(args.repo_root).resolve() if args.repo_root else resolve_repo_root()
    if args.skip_ai:
        args.smoke_ai = False

    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='mcp-setup.log',
        metadata={
            'tool': 'run_mcp_setup',
            'skip_install': args.skip_install,
            'skip_smoke': args.skip_smoke,
            'skip_ai': args.skip_ai,
        },
    )

    exit_code = 0
    try:
        if not args.skip_install:
            install_cmd = _build_install_command(args)
            evidence.emit('Installing MCP configs...')
            exit_code = evidence.run_command(install_cmd, cwd=root)
        if exit_code == 0 and not args.skip_smoke:
            smoke_cmds = _build_smoke_commands(args)
            for label, command in smoke_cmds:
                evidence.emit(label)
                exit_code = evidence.run_command(command, cwd=root)
                if exit_code != 0:
                    break
        if exit_code == 0:
            evidence.emit('MCP setup complete.')
        else:
            evidence.emit('MCP setup failed.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'mcp_setup',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _build_install_command(args: SimpleNamespace) -> List[str]:
    cmd = [sys.executable, '-m', 'tools.mcp.cli', 'install']
    if args.repo_root:
        cmd.extend(['--repo-root', args.repo_root])
    if args.clients:
        cmd.extend(['--clients', args.clients])
    if args.pycharm_config_root:
        cmd.extend(['--pycharm-config-root', args.pycharm_config_root])
    if args.pycharm_servers:
        cmd.extend(['--pycharm-servers', args.pycharm_servers])
    if args.junie_config:
        cmd.extend(['--junie-config', args.junie_config])
    if args.ai_config:
        cmd.extend(['--ai-config', args.ai_config])
    if args.shared_config:
        cmd.extend(['--shared-config', args.shared_config])
    if args.skip_shared:
        cmd.append('--skip-shared')
    if args.skip_venv:
        cmd.append('--skip-venv')
    if args.skip_pycharm:
        cmd.append('--skip-pycharm')
    if args.skip_ai:
        cmd.append('--skip-ai')
    if args.python_cmd:
        cmd.extend(['--python', args.python_cmd])
    if args.mcp_python:
        cmd.extend(['--mcp-python', args.mcp_python])
    return cmd


def _build_smoke_commands(args: SimpleNamespace) -> List[Tuple[str, List[str]]]:
    commands = []
    if args.mcp_config:
        commands.append(
            (
                'Smoke MCP config...',
                _build_smoke_command(args, ['--mcp-config', args.mcp_config]),
            )
        )
        return commands
    if args.smoke_junie:
        commands.append(
            (
                'Smoke Junie MCP config...',
                _build_smoke_command(args, ['--use-junie-config']),
            )
        )
    if args.smoke_ai:
        commands.append(
            (
                'Smoke AI Assistant MCP config...',
                _build_smoke_command(args, ['--use-ai-config']),
            )
        )
    return commands


def _build_smoke_command(args: SimpleNamespace, extra: List[str]) -> List[str]:
    cmd = [sys.executable, '-m', 'tools.mcp.cli', 'smoke']
    if args.repo_root:
        cmd.extend(['--repo-root', args.repo_root])
    if args.python_cmd:
        cmd.extend(['--python', args.python_cmd])
    if args.mcp_python:
        cmd.extend(['--mcp-python', args.mcp_python])
    if args.ensure_venv:
        cmd.append('--ensure-venv')
    if args.timeout:
        cmd.extend(['--timeout', str(args.timeout)])
    if args.servers:
        cmd.extend(['--servers', args.servers])
    cmd.extend(extra)
    return cmd


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
