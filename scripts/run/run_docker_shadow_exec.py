"""Materialize a local shadow repo for Docker-gated commands and execute inside it.

Responsibility: parse CLI input and delegate Docker shadow execution to the shared runtime.
Usage: python -m scripts.run.run_docker_shadow_exec --service gate-dev -- python -m ...
Boundary: CLI wiring only; runtime behavior lives in `scripts.run.docker_shadow_exec_runtime`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from scripts.run import docker_shadow_exec_host
from scripts.run import docker_shadow_exec_runtime
from scripts.run import docker_shadow_exec_shared as shadow_shared

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one repo command from a Docker-local shadow workspace.',
    add_completion=False,
    context_settings={
        'allow_extra_args': True,
        'ignore_unknown_options': True,
    },
)

SERVICE_OPTION = typer.Option(
    'gate-dev',
    '--service',
    help='Compose service name. Defaults to gate-dev.',
)

SHADOW_ROOT_OPTION = typer.Option(
    shadow_shared._DEFAULT_SHADOW_ROOT,
    '--shadow-root',
    help='Container-local shadow root path.',
)

SYNC_BACK_OPTION = typer.Option(
    shadow_shared._SYNC_BACK_NONE,
    '--sync-back',
    help='Whether to copy shadow worktree edits back to the host repo after execution.',
)

PREPARE_ONLY_OPTION = typer.Option(
    False,
    '--prepare-only',
    help='Materialize one explicit shadow root and exit without running a command.',
)

CLEANUP_ONLY_OPTION = typer.Option(
    False,
    '--cleanup-only',
    help='Remove one explicit shadow root and exit without running a command.',
)

REUSE_SHADOW_ROOT_OPTION = typer.Option(
    False,
    '--reuse-shadow-root',
    help='Reuse one explicit shadow root without re-materializing or cleaning it up.',
)

REFRESH_SHADOW_ROOT_OPTION = typer.Option(
    False,
    '--refresh-shadow-root',
    help='Refresh one explicit shadow root incrementally when it is still safe to do so.',
)

ENV_OPTION = typer.Option(
    None,
    '--env',
    help='Environment override passed through to the shadow command (KEY=VALUE).',
)


@app.command()
def run(
    ctx: typer.Context,
    service: str = SERVICE_OPTION,
    shadow_root: str = SHADOW_ROOT_OPTION,
    sync_back: str = SYNC_BACK_OPTION,
    prepare_only: bool = PREPARE_ONLY_OPTION,
    cleanup_only: bool = CLEANUP_ONLY_OPTION,
    reuse_shadow_root: bool = REUSE_SHADOW_ROOT_OPTION,
    refresh_shadow_root: bool = REFRESH_SHADOW_ROOT_OPTION,
    env_entries: Optional[List[str]] = ENV_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one command inside a Docker-local shadow repo."""
    command = shadow_shared._normalize_remainder(list(getattr(ctx, 'args', []) or []))
    parsed = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        service=str(service),
        shadow_root=str(shadow_root),
        sync_back=shadow_shared._normalize_sync_back(sync_back),
        prepare_only=bool(prepare_only),
        cleanup_only=bool(cleanup_only),
        reuse_shadow_root=bool(reuse_shadow_root),
        refresh_shadow_root=bool(refresh_shadow_root),
        env_entries=list(env_entries or []),
        command=command,
    )
    return _run(parsed)


def _run(parsed: SimpleNamespace) -> int:
    """Execute Docker shadow host/runtime dispatch."""
    shadow_shared._validate_parsed_modes(parsed)
    if os.environ.get(shadow_shared._DOCKER_GATE_MARKER_ENV) == '1':
        return docker_shadow_exec_runtime._run_container(parsed)
    return docker_shadow_exec_host._run_host(parsed)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    del argv
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
