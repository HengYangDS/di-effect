"""Generate weekly section-governance trend reports."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS,
)
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS,
)
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH,
)
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_QUALITY_INVENTORY_JSON_PATH,
)
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_ATLAS_PATH
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_BASELINE_PATH
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_CONFIG_PATH
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_HISTORY_PATH
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_HOTSPOT_LIMIT
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_WEEKLY_JSON_PATH
from di_effect_tooling.repo.governance_reporting_policy import SECTION_GOVERNANCE_WEEKLY_MD_PATH
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate weekly section-governance report.', add_completion=False)

ATLAS_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_ATLAS_PATH),
    '--atlas-path',
    help='Section-governance atlas JSON path.',
)
BASELINE_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_BASELINE_PATH) if SECTION_GOVERNANCE_BASELINE_PATH else None,
    '--baseline-path',
    help='Section-governance regression baseline path.',
)
CONFIG_OPTION_PATH = typer.Option(
    Path(SECTION_GOVERNANCE_CONFIG_PATH),
    '--section-config',
    help='Section-governance policy config path.',
)
OUTPUT_JSON_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_WEEKLY_JSON_PATH),
    '--output',
    help='Weekly JSON report path.',
)
OUTPUT_MD_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_WEEKLY_MD_PATH),
    '--output-md',
    help='Weekly Markdown report path.',
)
HISTORY_OPTION = typer.Option(
    Path(SECTION_GOVERNANCE_HISTORY_PATH),
    '--history-path',
    help='Weekly history JSONL path.',
)
HOTSPOT_LIMIT_OPTION = typer.Option(
    SECTION_GOVERNANCE_HOTSPOT_LIMIT,
    '--hotspot-limit',
    help='Maximum number of directory hotspots to report.',
)
QUALITY_INVENTORY_OPTION = typer.Option(
    Path(GOVERNANCE_QUALITY_INVENTORY_JSON_PATH),
    '--quality-inventory',
    help='Quality tooling inventory JSON path.',
)
QUALITY_HISTORY_OPTION = typer.Option(
    Path(GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH),
    '--quality-history-path',
    help='Quality tooling history JSONL path.',
)
QUALITY_MAX_UNCOVERED_CHECKS_OPTION = typer.Option(
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS,
    '--quality-max-uncovered-checks',
    help='Expected max uncovered check scripts.',
)
QUALITY_MAX_UNCOVERED_RUNS_OPTION = typer.Option(
    GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS,
    '--quality-max-uncovered-runs',
    help='Expected max uncovered run scripts.',
)
CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Run section governance only for changed files.',
)
BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base ref for --changed-only.',
)
HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head ref for --changed-only.',
)


@app.command()
def run(
    ctx: typer.Context,
    atlas_path: Path = ATLAS_OPTION,
    baseline_path: Optional[Path] = BASELINE_OPTION,
    section_config: Path = CONFIG_OPTION_PATH,
    output: Path = OUTPUT_JSON_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    history_path: Path = HISTORY_OPTION,
    hotspot_limit: int = HOTSPOT_LIMIT_OPTION,
    quality_inventory: Path = QUALITY_INVENTORY_OPTION,
    quality_history_path: Path = QUALITY_HISTORY_OPTION,
    quality_max_uncovered_checks: int = QUALITY_MAX_UNCOVERED_CHECKS_OPTION,
    quality_max_uncovered_runs: int = QUALITY_MAX_UNCOVERED_RUNS_OPTION,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run section governance and emit weekly trend reports."""
    args = SimpleNamespace(
        atlas_path=atlas_path,
        baseline_path=baseline_path,
        section_config=section_config,
        output=output,
        output_md=output_md,
        history_path=history_path,
        hotspot_limit=hotspot_limit,
        quality_inventory=quality_inventory,
        quality_history_path=quality_history_path,
        quality_max_uncovered_checks=quality_max_uncovered_checks,
        quality_max_uncovered_runs=quality_max_uncovered_runs,
        changed_only=changed_only,
        base=base,
        head=head,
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


def _abs_path(root: Path, path: Path) -> Path:
    """Resolve path against repository root."""
    return path if path.is_absolute() else (root / path)


def _run_section_governance(
    *,
    root: Path,
    atlas_path: Path,
    baseline_path: Optional[Path],
    section_config: Path,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> int:
    """Execute section-governance check and emit atlas payload."""
    command = [
        sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--warn-only',
        '--config',
        section_config.as_posix(),
        '--atlas-out',
        atlas_path.as_posix(),
    ]
    if baseline_path is not None:
        command.extend(['--trend-baseline', baseline_path.as_posix()])
    if changed_only:
        command.append('--changed-only')
        if base:
            command.extend(['--base', base])
        if head:
            command.extend(['--head', head])
    result = run_command(command, cwd=root)
    return int(result.returncode)


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON payload from path."""
    if not path.exists():
        return {}
    try:
        return json.loads(read_text(path, encoding='utf-8', errors='replace'))
    except (OSError, json.JSONDecodeError):
        return {}


def _directory_hotspots(atlas: Dict[str, object], *, limit: int) -> List[Dict[str, object]]:
    """Compute directory hotspots sorted by violation density."""
    directories = atlas.get('directories')
    if not isinstance(directories, dict):
        return []
    rows: List[Dict[str, object]] = []
    for directory, metrics in directories.items():
        if not isinstance(directory, str) or not isinstance(metrics, dict):
            continue
        violating = int(metrics.get('violating_files', 0))
        violations = int(metrics.get('violations', 0))
        if violating == 0 and violations == 0:
            continue
        rows.append(
            {
                'directory': directory,
                'violating_files': violating,
                'violations': violations,
                'sectioned_files': int(metrics.get('sectioned_files', 0)),
            }
        )
    rows.sort(
        key=lambda row: (-int(row['violations']), -int(row['violating_files']), row['directory'])
    )
    return rows[: max(limit, 1)]


def _load_history(path: Path) -> List[Dict[str, object]]:
    """Load JSONL history payload."""
    if not path.exists():
        return []
    entries: List[Dict[str, object]] = []
    for line in read_text(path, encoding='utf-8', errors='replace').splitlines():
        token = line.strip()
        if not token:
            continue
        try:
            payload = json.loads(token)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            entries.append(payload)
    return entries


def _append_history(path: Path, entry: Dict[str, object]) -> None:
    """Append a JSONL history entry."""
    output_path = ensure_output_file(path)
    with output_path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(entry, sort_keys=True) + '\n')


def _quality_counts(payload: Dict[str, object]) -> Dict[str, object]:
    """Extract quality tooling and runtime-surface counts from inventory payload."""
    summary = payload.get('summary') if isinstance(payload.get('summary'), dict) else {}
    tool_stacks = payload.get('tool_stacks') if isinstance(payload.get('tool_stacks'), dict) else {}
    tier_counts = (
        tool_stacks.get('tier_counts') if isinstance(tool_stacks.get('tier_counts'), dict) else {}
    )
    launcher_counts = (
        tool_stacks.get('launcher_counts')
        if isinstance(tool_stacks.get('launcher_counts'), dict)
        else {}
    )
    tool_stack_count = int(tool_stacks.get('stack_count', 0))
    launchable_tool_stack_count = int(
        summary.get('launchable_tool_stack_count', tool_stacks.get('launchable_count', 0))
    )
    return {
        'uncovered_check_script_count': int(summary.get('uncovered_check_script_count', 0)),
        'uncovered_run_script_count': int(summary.get('uncovered_run_script_count', 0)),
        'tool_stack_count': tool_stack_count,
        'default_enabled_tool_stack_count': int(tool_stacks.get('default_enabled_count', 0)),
        'launchable_tool_stack_count': launchable_tool_stack_count,
        'launcher_coverage_pct': float(
            summary.get('launcher_coverage_pct', tool_stacks.get('launcher_coverage_pct', 0.0))
        ),
        'compose_launcher_tool_stack_count': int(
            summary.get(
                'compose_launcher_tool_stack_count',
                tool_stacks.get('compose_launcher_count', 0),
            )
        ),
        'delegated_launcher_tool_stack_count': int(
            summary.get(
                'delegated_launcher_tool_stack_count',
                tool_stacks.get('delegated_launcher_count', 0),
            )
        ),
        'multi_variant_tool_stack_count': int(
            summary.get('multi_variant_tool_stack_count', tool_stacks.get('multi_variant_count', 0))
        ),
        'readme_only_tool_stack_count': int(launcher_counts.get('readme-only', 0)),
        'runtime_surface_complete': (
            tool_stack_count == launchable_tool_stack_count
            and int(launcher_counts.get('readme-only', 0)) == 0
        ),
        'primary_tool_stack_count': int(tier_counts.get('primary', 0)),
        'exploratory_tool_stack_count': int(tier_counts.get('exploratory', 0)),
    }


def _build_quality_snapshot(
    quality_payload: Dict[str, object],
    *,
    previous: Optional[Dict[str, object]],
    max_uncovered_checks: int,
    max_uncovered_runs: int,
) -> Dict[str, object]:
    """Build quality tooling trend snapshot."""
    current = _quality_counts(quality_payload)
    current_checks = current['uncovered_check_script_count']
    current_runs = current['uncovered_run_script_count']
    previous_checks = int((previous or {}).get('uncovered_check_script_count', 0))
    previous_runs = int((previous or {}).get('uncovered_run_script_count', 0))
    current_launchable = int(current.get('launchable_tool_stack_count', 0))
    previous_launchable = int((previous or {}).get('launchable_tool_stack_count', 0))
    within_threshold = current_checks <= int(max_uncovered_checks) and current_runs <= int(
        max_uncovered_runs
    )
    snapshot = dict(current)
    snapshot.update(
        {
            'uncovered_check_script_count': current_checks,
            'delta_uncovered_check_script_count': current_checks - previous_checks,
            'uncovered_run_script_count': current_runs,
            'delta_uncovered_run_script_count': current_runs - previous_runs,
            'delta_launchable_tool_stack_count': current_launchable - previous_launchable,
            'max_uncovered_checks': int(max_uncovered_checks),
            'max_uncovered_runs': int(max_uncovered_runs),
            'within_threshold': within_threshold,
        }
    )
    return snapshot


def _build_weekly_payload(
    atlas: Dict[str, object],
    *,
    generated_at: str,
    gate_exit_code: int,
    hotspot_limit: int,
    previous: Optional[Dict[str, object]],
    quality_snapshot: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Build weekly report payload."""
    summary = atlas.get('summary') if isinstance(atlas.get('summary'), dict) else {}
    trend = atlas.get('trend') if isinstance(atlas.get('trend'), dict) else {}
    current_violations = int(summary.get('violations', 0))
    current_violating_files = int(summary.get('violating_files', 0))
    previous_violations = int((previous or {}).get('violations', 0))
    previous_violating_files = int((previous or {}).get('violating_files', 0))
    return {
        'generated_at_utc': generated_at,
        'gate_exit_code': gate_exit_code,
        'summary': summary,
        'trend': trend,
        'delta': {
            'violations': current_violations - previous_violations,
            'violating_files': current_violating_files - previous_violating_files,
        },
        'hotspots': _directory_hotspots(atlas, limit=hotspot_limit),
        'quality_inventory': quality_snapshot if isinstance(quality_snapshot, dict) else {},
    }


def _render_markdown(report: Dict[str, object]) -> str:
    """Render weekly report Markdown."""
    summary = report.get('summary', {})
    trend = report.get('trend', {})
    delta = report.get('delta', {})
    hotspots = list(report.get('hotspots', []))
    quality_inventory = (
        report.get('quality_inventory') if isinstance(report.get('quality_inventory'), dict) else {}
    )
    lines = [
        '# Section Governance Weekly Report',
        '',
        '- Generated at (UTC): {0}'.format(report.get('generated_at_utc', 'unknown')),
        '- Gate exit code: {0}'.format(report.get('gate_exit_code', 1)),
        '- Regressed: {0}'.format('yes' if bool(trend.get('has_regression')) else 'no'),
        '',
        '---',
        '',
        '## Snapshot',
        '',
        '| Metric | Value |',
        '| --- | ---: |',
        '| Files scanned | {0} |'.format(int(summary.get('files', 0))),
        '| Sectioned files | {0} |'.format(int(summary.get('sectioned_files', 0))),
        '| Violating files | {0} |'.format(int(summary.get('violating_files', 0))),
        '| Violations | {0} |'.format(int(summary.get('violations', 0))),
        '| Delta violations | {0} |'.format(int(delta.get('violations', 0))),
        '| Delta violating files | {0} |'.format(int(delta.get('violating_files', 0))),
        '',
        '---',
        '',
        '## Hotspots',
        '',
    ]
    if not hotspots:
        lines.append('No violating directories in this run.')
    else:
        lines.extend(
            [
                '| Directory | Violating Files | Violations | Sectioned Files |',
                '| --- | ---: | ---: | ---: |',
            ]
        )
        for row in hotspots:
            lines.append(
                '| `{0}` | {1} | {2} | {3} |'.format(
                    row.get('directory', '.'),
                    int(row.get('violating_files', 0)),
                    int(row.get('violations', 0)),
                    int(row.get('sectioned_files', 0)),
                )
            )
    lines.extend(
        [
            '',
            '---',
            '',
            '## Quality Tooling Trend',
            '',
            '| Metric | Value |',
            '| --- | ---: |',
            '| Uncovered checks | {0} |'.format(
                int(quality_inventory.get('uncovered_check_script_count', 0))
            ),
            '| Delta uncovered checks | {0} |'.format(
                int(quality_inventory.get('delta_uncovered_check_script_count', 0))
            ),
            '| Uncovered run scripts | {0} |'.format(
                int(quality_inventory.get('uncovered_run_script_count', 0))
            ),
            '| Delta uncovered run scripts | {0} |'.format(
                int(quality_inventory.get('delta_uncovered_run_script_count', 0))
            ),
            '| Tool stacks tracked | {0} |'.format(
                int(quality_inventory.get('tool_stack_count', 0))
            ),
            '| Primary tool stacks | {0} |'.format(
                int(quality_inventory.get('primary_tool_stack_count', 0))
            ),
            '| Exploratory tool stacks | {0} |'.format(
                int(quality_inventory.get('exploratory_tool_stack_count', 0))
            ),
            '| Default-enabled tool stacks | {0} |'.format(
                int(quality_inventory.get('default_enabled_tool_stack_count', 0))
            ),
            '| Launchable tool stacks | {0} |'.format(
                int(quality_inventory.get('launchable_tool_stack_count', 0))
            ),
            '| Delta launchable tool stacks | {0} |'.format(
                int(quality_inventory.get('delta_launchable_tool_stack_count', 0))
            ),
            '| Launcher coverage | {0}% |'.format(
                quality_inventory.get('launcher_coverage_pct', 0.0)
            ),
            '| Compose-launcher stacks | {0} |'.format(
                int(quality_inventory.get('compose_launcher_tool_stack_count', 0))
            ),
            '| Delegated-launcher stacks | {0} |'.format(
                int(quality_inventory.get('delegated_launcher_tool_stack_count', 0))
            ),
            '| Multi-variant tool stacks | {0} |'.format(
                int(quality_inventory.get('multi_variant_tool_stack_count', 0))
            ),
            '| Readme-only tool stacks | {0} |'.format(
                int(quality_inventory.get('readme_only_tool_stack_count', 0))
            ),
            '| Runtime surface complete | {0} |'.format(
                'yes' if bool(quality_inventory.get('runtime_surface_complete')) else 'no'
            ),
            '| Max uncovered checks | {0} |'.format(
                int(quality_inventory.get('max_uncovered_checks', 0))
            ),
            '| Max uncovered run scripts | {0} |'.format(
                int(quality_inventory.get('max_uncovered_runs', 0))
            ),
            '| Within threshold | {0} |'.format(
                'yes' if bool(quality_inventory.get('within_threshold')) else 'no'
            ),
            '',
            '---',
            '',
            '## Governance Actions',
            '',
            '1. Keep `section_governance.toml` and exception registry synchronized with repo scope.',
            '1. Run `python -m scripts.maintenance.scaffold_section_headers --changed-only` before gate runs.',
            '1. Review quality tooling uncovered-script trend and shrink allowlists over time.',
            '1. Keep this weekly report and governance scorecard archived for trend review.',
            '',
        ]
    )
    return '\n'.join(lines)


def _run(args: SimpleNamespace) -> int:
    """Execute weekly report generation."""
    root = repo_root()
    atlas_path = _abs_path(root, args.atlas_path)
    baseline_path = _abs_path(root, args.baseline_path) if args.baseline_path is not None else None
    section_config = _abs_path(root, args.section_config)
    output_json = _abs_path(root, args.output)
    output_md = _abs_path(root, args.output_md)
    history_path = _abs_path(root, args.history_path)
    quality_inventory_path = _abs_path(root, args.quality_inventory)
    quality_history_path = _abs_path(root, args.quality_history_path)

    gate_exit_code = _run_section_governance(
        root=root,
        atlas_path=atlas_path,
        baseline_path=baseline_path,
        section_config=section_config,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
    )
    atlas = _load_json(atlas_path)
    if not atlas:
        emit_line(
            'Failed to load section-governance atlas: {0}'.format(atlas_path), file=sys.stderr
        )
        return 1

    history = _load_history(history_path)
    previous = history[-1] if history else None
    quality_inventory_payload = _load_json(quality_inventory_path)
    quality_history = _load_history(quality_history_path)
    previous_quality = quality_history[-1] if quality_history else None
    quality_snapshot = _build_quality_snapshot(
        quality_inventory_payload,
        previous=previous_quality if isinstance(previous_quality, dict) else None,
        max_uncovered_checks=int(args.quality_max_uncovered_checks),
        max_uncovered_runs=int(args.quality_max_uncovered_runs),
    )
    generated_at = utc_now()
    report = _build_weekly_payload(
        atlas,
        generated_at=generated_at,
        gate_exit_code=gate_exit_code,
        hotspot_limit=int(args.hotspot_limit),
        previous=previous if isinstance(previous, dict) else None,
        quality_snapshot=quality_snapshot,
    )
    _append_history(
        history_path,
        {
            'generated_at_utc': generated_at,
            'violations': int(report.get('summary', {}).get('violations', 0)),
            'violating_files': int(report.get('summary', {}).get('violating_files', 0)),
            'files': int(report.get('summary', {}).get('files', 0)),
        },
    )
    _append_history(
        quality_history_path,
        {
            'generated_at_utc': generated_at,
            'uncovered_check_script_count': int(
                report.get('quality_inventory', {}).get('uncovered_check_script_count', 0)
            ),
            'uncovered_run_script_count': int(
                report.get('quality_inventory', {}).get('uncovered_run_script_count', 0)
            ),
            'launchable_tool_stack_count': int(
                report.get('quality_inventory', {}).get('launchable_tool_stack_count', 0)
            ),
            'launcher_coverage_pct': float(
                report.get('quality_inventory', {}).get('launcher_coverage_pct', 0.0)
            ),
            'within_threshold': bool(report.get('quality_inventory', {}).get('within_threshold')),
            'runtime_surface_complete': bool(
                report.get('quality_inventory', {}).get('runtime_surface_complete')
            ),
        },
    )
    write_text(ensure_output_file(output_json), json.dumps(report, indent=2, sort_keys=True) + '\n')
    write_text(ensure_output_file(output_md), _render_markdown(report))
    emit_line('Governance weekly report generated: {0} and {1}'.format(output_json, output_md))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
