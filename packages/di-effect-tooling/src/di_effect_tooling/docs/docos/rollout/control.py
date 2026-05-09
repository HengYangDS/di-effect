"""DocOS rollout CLI and runtime control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional

import di_effect_tooling.docs.docos.rollout.batches as rollout_batches
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.rollout.planning import merge_rollout_defaults
from di_effect_tooling.docs.docos.rollout.planning import select_rollout_batches
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run DocOS rollout batches.', add_completion=False)

CONTRACTS_STRICT_PATH_OPTION = typer.Option(
    None,
    '--contracts-strict-path',
    help='Path that must pass contracts before warn-only global scan.',
)


@app.command(name='run', help='Run rollout batches.')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option('check', '--mode', help='Rollout mode: list, check, or apply.'),
    from_batch: str = typer.Option('baseline', '--from', help='First batch to run.'),
    to_batch: str = typer.Option('cleanup', '--to', help='Last batch to run.'),
    defaults: str = typer.Option(
        '.config/tooling/docs/docos_defaults.toml',
        '--defaults',
        help='Repo-local rollout defaults file.',
    ),
    non_interactive: bool = typer.Option(True, '--non-interactive/--interactive'),
    with_cleanup: bool = typer.Option(True, '--cleanup/--no-cleanup'),
    fail_fast: bool = typer.Option(True, '--fail-fast/--no-fail-fast'),
    report_root: str = typer.Option('var/reports/docos', '--report-root'),
    contracts_warn_only: bool = typer.Option(True, '--contracts-warn-only/--contracts-fail'),
    uniqueness_warn_only: bool = typer.Option(True, '--uniqueness-warn-only/--uniqueness-fail'),
    uniqueness_threshold: float = typer.Option(0.95, '--uniqueness-threshold'),
    quality_root: str = typer.Option('.', '--quality-root'),
    contracts_strict_paths: Optional[List[str]] = CONTRACTS_STRICT_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispatch DocOS rollout through the local command runtime."""
    _ = non_interactive
    if isinstance(contracts_strict_paths, (list, tuple)):
        contracts_strict_paths = list(contracts_strict_paths)
    else:
        contracts_strict_paths = []
    root = repo_root()
    return run_local_prepared_command(
        locals(),
        runner=run_docos_rollout,
        runner_kwargs={'root': root, 'emit': emit_line},
    )


# ============================================================================
# Public API
# ============================================================================


def run_docos_rollout(
    args: DynamicValue,
    *,
    root: Path,
    emit: Callable[..., None] = emit_line,
    command_runner: Callable[..., object] = run_command,
) -> int:
    """Run selected DocOS rollout batches."""
    merge_rollout_defaults(args, root, defaults_path=args.defaults)
    selected = select_rollout_batches(args.from_batch, args.to_batch)
    if args.mode == 'list':
        for batch in selected:
            emit(batch)
        return 0
    handlers = rollout_batches.build_batch_handlers()
    report_root = root / args.report_root
    report_root.mkdir(parents=True, exist_ok=True)
    context = rollout_batches.RolloutBatchContext(
        root=root,
        report_root=report_root,
        mode=args.mode,
        with_cleanup=bool(args.with_cleanup),
        contracts_warn_only=bool(args.contracts_warn_only),
        uniqueness_warn_only=bool(args.uniqueness_warn_only),
        uniqueness_threshold=float(args.uniqueness_threshold),
        quality_root=args.quality_root,
        contracts_strict_paths=list(args.contracts_strict_paths or []),
        command_runner=command_runner,
        emit=emit,
    )
    final_code = 0
    for batch in selected:
        handler = handlers[batch]
        exit_code = handler(context)
        _write_batch_report(report_root, batch, exit_code)
        if exit_code == 0:
            continue
        emit(f'Batch failed: {batch}')
        final_code = exit_code
        if args.fail_fast:
            break
    return final_code


# ============================================================================
# Private Helpers
# ============================================================================


def _write_batch_report(report_root: Path, batch: str, exit_code: int) -> None:
    content = '{{"batch":"{}","exit_code":{},"ok":{}}}\n'.format(
        batch,
        exit_code,
        'true' if exit_code == 0 else 'false',
    )
    write_text_path(report_root / f'{batch}.json', content, encoding='utf-8')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
