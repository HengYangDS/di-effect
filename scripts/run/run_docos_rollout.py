#!/usr/bin/env python
"""Run DocOS rollout batches in a non-interactive pipeline."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_now_timestamp
from di_effect_tooling.docs.rollout import DOCOS_DEFAULT_BATCHES
from di_effect_tooling.docs.rollout import coerce_string_list
from di_effect_tooling.docs.rollout import merge_rollout_defaults
from di_effect_tooling.docs.rollout import select_rollout_batches
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_DEFAULTS = '.config/tooling/docs/docos_defaults.toml'
DEFAULT_REPORT_ROOT = 'var/reports/docos'
BATCHES = list(DOCOS_DEFAULT_BATCHES)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run DocOS rollout batches.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option('apply', '--mode', help='Mode: apply, check, or list.'),
    from_batch: str = typer.Option('baseline', '--from', help='Start batch id.'),
    to_batch: str = typer.Option('cleanup', '--to', help='End batch id.'),
    defaults: str = typer.Option(DEFAULT_DEFAULTS, '--defaults', help='Defaults TOML path.'),
    non_interactive: bool = typer.Option(
        True,
        '--non-interactive/--interactive',
        help='Reserved flag for compatibility.',
    ),
    with_cleanup: bool = typer.Option(
        True,
        '--with-cleanup/--no-cleanup',
        help='Run cleanup behavior.',
    ),
    fail_fast: bool = typer.Option(
        True,
        '--fail-fast/--continue-on-error',
        help='Stop at first failing batch.',
    ),
    report_root: str = typer.Option(DEFAULT_REPORT_ROOT, '--report-root', help='Report root.'),
    contracts_warn_only: bool = typer.Option(
        True,
        '--contracts-warn-only/--contracts-fail',
        help='Warn-only mode for contracts check.',
    ),
    uniqueness_warn_only: bool = typer.Option(
        True,
        '--uniqueness-warn-only/--uniqueness-fail',
        help='Warn-only mode for uniqueness check.',
    ),
    uniqueness_threshold: float = typer.Option(
        0.95,
        '--uniqueness-threshold',
        help='Uniqueness ratio threshold.',
    ),
    quality_root: str = typer.Option(
        '.',
        '--quality-root',
        help='Repo-relative root for DocOS quality checks.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run rollout batches."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        mode=mode,
        from_batch=from_batch,
        to_batch=to_batch,
        defaults=defaults,
        non_interactive=non_interactive,
        with_cleanup=with_cleanup,
        fail_fast=fail_fast,
        report_root=report_root,
        contracts_warn_only=contracts_warn_only,
        uniqueness_warn_only=uniqueness_warn_only,
        uniqueness_threshold=uniqueness_threshold,
        quality_root=quality_root,
        contracts_strict_paths=[],
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute selected DocOS rollout batches with shared context."""
    root = repo_root()
    merge_rollout_defaults(args, root, defaults_path=args.defaults)
    report_root = resolve_repo_path(root, args.report_root)
    report_root.mkdir(parents=True, exist_ok=True)

    if args.mode == 'list':
        for item in BATCHES:
            emit_line(item)
        return 0
    if args.mode not in {'apply', 'check'}:
        emit_line('mode must be apply, check, or list', file=sys.stderr)
        return 2

    try:
        selected = select_rollout_batches(args.from_batch, args.to_batch, batches=BATCHES)
    except ValueError:
        emit_line('No batches selected.', file=sys.stderr)
        return 2

    context = {
        'root': root,
        'report_root': report_root,
        'mode': args.mode,
        'with_cleanup': args.with_cleanup,
        'contracts_warn_only': args.contracts_warn_only,
        'uniqueness_warn_only': args.uniqueness_warn_only,
        'uniqueness_threshold': args.uniqueness_threshold,
        'quality_root': args.quality_root,
        'contracts_strict_paths': args.contracts_strict_paths,
    }
    handlers = _batch_handlers()
    failures: List[str] = []
    for batch in selected:
        emit_line('=== {0} ==='.format(batch))
        status = handlers[batch](context)
        _write_batch_status(report_root, batch, status)
        if status != 0:
            failures.append(batch)
            emit_line('Batch failed: {0}'.format(batch), file=sys.stderr)
            if args.fail_fast:
                break

    if failures:
        emit_line('DocOS rollout failed batches: {0}'.format(', '.join(failures)), file=sys.stderr)
        return 1
    emit_line('DocOS rollout completed successfully.')
    return 0


def _batch_handlers() -> Dict[str, Callable[[dict], int]]:
    """Return rollout batch handler mapping."""
    return {
        'baseline': _run_baseline,
        'plan': _run_plan,
        'control-plane': _run_control_plane,
        'scaffold': _run_scaffold,
        'quality': _run_quality,
        'rebalance': _run_rebalance,
        'cleanup': _run_cleanup,
    }


def _run_baseline(context: dict) -> int:
    """Capture baseline documentation metrics artifact."""
    root = context['root']
    report_root = context['report_root']
    result = run_command(
        [sys.executable, 'scripts/checks/check_doc_metrics.py', '--json'],
        cwd=root,
    )
    if result.returncode != 0:
        return result.returncode
    source = root / 'var' / 'artifacts' / 'docs' / 'metrics.json'
    if not source.exists():
        emit_line('metrics output not found: {0}'.format(source), file=sys.stderr)
        return 1
    metrics_path = ensure_output_file(report_root / 'baseline-metrics.json')
    write_text(
        metrics_path,
        read_text(source, encoding='utf-8'),
        encoding='utf-8',
        newline='\n',
    )
    return 0


def _run_plan(context: dict) -> int:
    """Write rollout plan/change note artifact."""
    root = context['root']
    note_path = root / 'changes' / '2026-03-03-docos-rollout.md'
    if context.get('mode') == 'check':
        return 0
    if note_path.exists():
        return 0
    note_text = '\n'.join(
        [
            '# 2026-03-03 DocOS Rollout',
            '',
            '- Status: Active',
            '- Scope: Global documentation governance foundation',
            '- Mode: Non-interactive batch rollout',
            '- Notes: Control plane + scaffold + quality gates + cleanup reports',
            '',
            '## Applied Defaults',
            '',
            '- Batch range: baseline -> cleanup',
            '- Contracts check: warn-only',
            '- Uniqueness check: warn-only',
            '- Cleanup enabled: true',
            '',
            '## Artifacts',
            '',
            '- var/reports/docos/',
            '',
        ]
    )
    write_text(note_path, note_text, encoding='utf-8', newline='\n')
    return 0


def _run_control_plane(context: dict) -> int:
    """Sync control-plane registry from canonical filesystem source."""
    root = context['root']
    command = build_module_command(
        'scripts.docs.generate_ssot_views',
        '--source',
        'filesystem',
        '--prune',
    )
    if context.get('mode') == 'check':
        command.append('--check')
    return run_command(command, cwd=root).returncode


def _run_scaffold(context: dict) -> int:
    """Run new-doc scaffold smoke check."""
    root = context['root']
    command = build_module_command(
        'scripts.docs.new_doc',
        '--title',
        'DocOS Scaffold Smoke',
        '--domain',
        'GUIDE',
        '--dry-run',
    )
    return run_command(command, cwd=root).returncode


def _run_quality(context: dict) -> int:
    """Run DocOS quality checks: contracts, uniqueness, and registry integrity."""
    root = context['root']
    quality_root = str(context.get('quality_root', '.'))
    strict_paths = coerce_string_list(context.get('contracts_strict_paths', []))
    contracts_warn_only = bool(context.get('contracts_warn_only', True))
    if contracts_warn_only and strict_paths:
        strict_contracts = build_module_command(
            'scripts.checks.check_doc_contracts',
            '--root',
            quality_root,
        )
        strict_contracts.extend(strict_paths)
        code = run_command(strict_contracts, cwd=root).returncode
        if code != 0:
            return code

    contracts = build_module_command(
        'scripts.checks.check_doc_contracts',
        '--root',
        quality_root,
    )
    uniqueness = build_module_command(
        'scripts.checks.check_doc_uniqueness',
        '--root',
        quality_root,
        '--threshold',
        str(context.get('uniqueness_threshold', 0.95)),
    )
    if contracts_warn_only:
        contracts.append('--warn-only')
    if context.get('uniqueness_warn_only', True):
        uniqueness.append('--warn-only')
    for command in [contracts, uniqueness]:
        code = run_command(command, cwd=root).returncode
        if code != 0:
            return code

    # Registry integrity checks: completeness, machine doc schema,
    # stable path integrity, sidecar validation, filename/path guidance,
    # and heading numbering.
    integrity_checks = [
        build_module_command('scripts.checks.check_doc_registry_completeness'),
        build_module_command('scripts.checks.check_machine_doc_schema'),
        build_module_command('scripts.checks.check_stable_path_integrity'),
        build_module_command('scripts.checks.check_doc_sidecars'),
        build_module_command('scripts.checks.check_doc_filename_casing'),
        build_module_command('scripts.checks.check_doc_path_guidance'),
        build_module_command('scripts.checks.check_doc_heading_numbering'),
    ]
    for command in integrity_checks:
        code = run_command(command, cwd=root).returncode
        if code != 0:
            return code
    return 0


def _run_rebalance(context: dict) -> int:
    """Generate DocOS rebalance report artifacts."""
    root = context['root']
    command = build_module_command(
        'scripts.maintenance.rebalance_docs',
        '--config',
        '.config/tooling/docs/rebalance.toml',
        '--config-section',
        'rebalance',
    )
    return run_command(command, cwd=root).returncode


def _run_cleanup(context: dict) -> int:
    """Apply cleanup tasks, generate reports, and final consistency check."""
    if not context.get('with_cleanup', True):
        return 0
    root = context['root']
    report_root = context['report_root']
    _cleanup_reports(report_root)
    _cleanup_redirects(root / 'docs' / 'ssot' / '_meta' / 'redirects.toml')

    # Generate health and stale reports.
    for report_module in [
        'scripts.docs.generate_health_report',
        'scripts.docs.generate_stale_report',
    ]:
        code = run_command(
            build_module_command(report_module),
            cwd=root,
        ).returncode
        if code != 0:
            emit_line('Report generation failed: {0}'.format(report_module), file=sys.stderr)
            return code

    command = build_module_command(
        'scripts.docs.generate_ssot_views',
        '--source',
        'filesystem',
        '--prune',
        '--check',
    )
    return run_command(command, cwd=root).returncode


def _cleanup_reports(report_root: Path) -> None:
    """Remove temporary rollout report directory when present."""
    tmp_path = report_root / 'tmp'
    if tmp_path.exists():
        shutil.rmtree(str(tmp_path))


def _cleanup_redirects(path: Path) -> None:
    """Remove duplicate redirect entries by source marker."""
    if not path.exists():
        return
    lines = read_lines(path, encoding='utf-8')
    seen = set()
    output: List[str] = []
    for line in lines:
        if line.strip().startswith('from = '):
            marker = line.strip()
            if marker in seen:
                continue
            seen.add(marker)
        output.append(line)
    write_text(path, '\n'.join(output).rstrip() + '\n', encoding='utf-8', newline='\n')


def _write_batch_status(report_root: Path, batch: str, status: int) -> None:
    """Persist per-batch rollout status JSON artifact."""
    payload = {
        'stage': batch,
        'status': status,
        'timestamp': utc_now_timestamp(),
    }
    path = ensure_output_file(report_root / '{0}.json'.format(batch))
    write_json_document(
        path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
