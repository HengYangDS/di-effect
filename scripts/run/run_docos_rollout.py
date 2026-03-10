#!/usr/bin/env python
"""Run DocOS v2 rollout batches in a non-interactive pipeline."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_now_timestamp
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
BATCHES = [
    'batch-00',
    'batch-01',
    'batch-02',
    'batch-03',
    'batch-04',
    'batch-05',
    'batch-06',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run DocOS v2 rollout batches.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option('apply', '--mode', help='Mode: apply, check, or list.'),
    from_batch: str = typer.Option('batch-00', '--from', help='Start batch id.'),
    to_batch: str = typer.Option('batch-06', '--to', help='End batch id.'),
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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run rollout batches."""
    args = SimpleNamespace(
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
        contracts_strict_paths=[],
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
    """Execute selected DocOS rollout batches with shared context."""
    root = repo_root()
    _merge_defaults(args, root)
    report_root = resolve_repo_path(root, args.report_root)
    report_root.mkdir(parents=True, exist_ok=True)

    if args.mode == 'list':
        for item in BATCHES:
            emit_line(item)
        return 0
    if args.mode not in {'apply', 'check'}:
        emit_line('mode must be apply, check, or list', file=sys.stderr)
        return 2

    selected = _select_batches(args.from_batch, args.to_batch)
    if not selected:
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


def _merge_defaults(args: SimpleNamespace, root: Path) -> None:
    """Apply default values from the rollout defaults TOML."""
    defaults_path = resolve_repo_path(root, args.defaults)
    if not defaults_path.exists():
        return
    payload = tomllib.loads(read_text(defaults_path, encoding='utf-8'))
    rollout = payload.get('rollout', {}) if isinstance(payload, dict) else {}
    checks = payload.get('checks', {}) if isinstance(payload, dict) else {}
    reports = payload.get('reports', {}) if isinstance(payload, dict) else {}

    if args.mode == 'apply':
        args.mode = rollout.get('mode', args.mode)
    if args.from_batch == 'batch-00':
        args.from_batch = rollout.get('from', args.from_batch)
    if args.to_batch == 'batch-06':
        args.to_batch = rollout.get('to', args.to_batch)
    if args.non_interactive is True:
        args.non_interactive = bool(rollout.get('non_interactive', args.non_interactive))
    if args.with_cleanup is True:
        args.with_cleanup = bool(rollout.get('with_cleanup', args.with_cleanup))
    if args.fail_fast is True:
        args.fail_fast = bool(rollout.get('fail_fast', args.fail_fast))
    if args.contracts_warn_only is True:
        args.contracts_warn_only = bool(checks.get('contracts_warn_only', args.contracts_warn_only))
    if args.uniqueness_warn_only is True:
        args.uniqueness_warn_only = bool(
            checks.get('uniqueness_warn_only', args.uniqueness_warn_only)
        )
    if args.uniqueness_threshold == 0.95:
        args.uniqueness_threshold = float(
            checks.get('uniqueness_threshold', args.uniqueness_threshold)
        )
    if not args.contracts_strict_paths:
        args.contracts_strict_paths = _coerce_string_list(
            checks.get('contracts_strict_paths', args.contracts_strict_paths)
        )
    if args.report_root == DEFAULT_REPORT_ROOT:
        args.report_root = str(reports.get('root', args.report_root))


def _coerce_string_list(value: object) -> List[str]:
    """Return a normalized list of non-empty strings."""
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            items.append(text)
    return items


def _select_batches(start: str, end: str) -> List[str]:
    """Return contiguous batch identifiers between start and end."""
    if start not in BATCHES or end not in BATCHES:
        return []
    start_idx = BATCHES.index(start)
    end_idx = BATCHES.index(end)
    if end_idx < start_idx:
        return []
    return BATCHES[start_idx : end_idx + 1]


def _batch_handlers() -> Dict[str, Callable[[dict], int]]:
    """Return rollout batch handler mapping."""
    return {
        'batch-00': _batch_00_baseline,
        'batch-01': _batch_01_plan,
        'batch-02': _batch_02_control_plane,
        'batch-03': _batch_03_scaffold,
        'batch-04': _batch_04_quality,
        'batch-05': _batch_05_rebalance,
        'batch-06': _batch_06_cleanup,
    }


def _batch_00_baseline(context: dict) -> int:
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
    metrics_path = ensure_output_file(report_root / 'batch-00-metrics.json')
    write_text(
        metrics_path,
        read_text(source, encoding='utf-8'),
        encoding='utf-8',
        newline='\n',
    )
    return 0


def _batch_01_plan(context: dict) -> int:
    """Write rollout plan/change note artifact."""
    root = context['root']
    note_path = root / 'changes' / '2026-03-03-docos-v2-rollout.md'
    if context.get('mode') == 'check':
        return 0
    if note_path.exists():
        return 0
    note_text = '\n'.join(
        [
            '# 2026-03-03 DocOS v2 Rollout',
            '',
            '- Status: Active',
            '- Scope: Global documentation governance foundation',
            '- Mode: Non-interactive batch rollout',
            '- Notes: Control plane + scaffold + quality gates + cleanup reports',
            '',
            '## Applied Defaults',
            '',
            '- Batch range: batch-00 -> batch-06',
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


def _batch_02_control_plane(context: dict) -> int:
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


def _batch_03_scaffold(context: dict) -> int:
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


def _batch_04_quality(context: dict) -> int:
    """Run DocOS quality checks for contracts and uniqueness."""
    root = context['root']
    strict_paths = _coerce_string_list(context.get('contracts_strict_paths', []))
    contracts_warn_only = bool(context.get('contracts_warn_only', True))
    if contracts_warn_only and strict_paths:
        strict_contracts = build_module_command(
            'scripts.checks.check_doc_contracts',
            '--root',
            'docs',
        )
        strict_contracts.extend(strict_paths)
        code = run_command(strict_contracts, cwd=root).returncode
        if code != 0:
            return code

    contracts = build_module_command('scripts.checks.check_doc_contracts', '--root', 'docs')
    uniqueness = build_module_command(
        'scripts.checks.check_doc_uniqueness',
        '--root',
        'docs',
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
    return 0


def _batch_05_rebalance(context: dict) -> int:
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


def _batch_06_cleanup(context: dict) -> int:
    """Apply cleanup tasks and final control-plane consistency check."""
    if not context.get('with_cleanup', True):
        return 0
    root = context['root']
    report_root = context['report_root']
    _cleanup_reports(report_root)
    _cleanup_redirects(root / 'docs' / 'ssot' / '_meta' / 'redirects.toml')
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
    lines = read_text(path, encoding='utf-8').splitlines()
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
        'batch': batch,
        'status': status,
        'timestamp': utc_now_timestamp(),
    }
    path = ensure_output_file(report_root / '{0}.json'.format(batch))
    write_text(path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
