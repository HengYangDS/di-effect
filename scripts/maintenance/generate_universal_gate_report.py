#!/usr/bin/env python
"""Generate a universal-gate telemetry summary report."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPORT_SCHEMA_VERSION = 1
DEFAULT_TELEMETRY_PATH = Path('var/system/telemetry.jsonl')
DEFAULT_OUTPUT_JSON = Path('var/reports/system/universal_gate/summary.json')
DEFAULT_OUTPUT_MD = Path('var/reports/system/universal_gate/summary.md')
_ORDERED_STAGES = ('scaffold', 'edit', 'commit', 'push', 'ci_fast', 'ci_full', 'scheduled')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate universal-gate telemetry report.', add_completion=False)

TELEMETRY_PATH_OPTION = typer.Option(
    DEFAULT_TELEMETRY_PATH,
    '--telemetry-path',
    help='Universal-gate telemetry JSONL path.',
)

OUTPUT_JSON_OPTION = typer.Option(
    DEFAULT_OUTPUT_JSON,
    '--output-json',
    help='Machine-readable summary report path.',
)

OUTPUT_MARKDOWN_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-markdown',
    help='Markdown summary report path.',
)


@app.command()
def run(
    ctx: typer.Context,
    telemetry_path: Path = TELEMETRY_PATH_OPTION,
    output_json: Path = OUTPUT_JSON_OPTION,
    output_markdown: Path = OUTPUT_MARKDOWN_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate a universal-gate summary report from telemetry JSONL."""
    args = SimpleNamespace(
        telemetry_path=telemetry_path,
        output_json=output_json,
        output_markdown=output_markdown,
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
    """Generate universal-gate JSON and Markdown summary reports."""
    root = repo_root()
    telemetry_path = _resolve_path(root, args.telemetry_path)
    output_json = _resolve_path(root, args.output_json)
    output_markdown = _resolve_path(root, args.output_markdown)
    rows = load_jsonl_objects(telemetry_path)
    payload = _build_summary_payload(rows)
    _write_json(output_json, payload)
    _write_markdown(output_markdown, _render_markdown(payload))
    emit_line(
        'Generated universal-gate report: runs={0} success={1} failed={2} json={3} markdown={4}'.format(
            int(payload['summary']['run_count']),
            int(payload['summary']['success_count']),
            int(payload['summary']['failed_count']),
            output_json.as_posix(),
            output_markdown.as_posix(),
        )
    )
    return 0


def _resolve_path(root: Path, path_value: Path) -> Path:
    """Resolve one path against repository root."""
    return path_value if path_value.is_absolute() else (root / path_value)


def _build_summary_payload(rows: List[Dict[str, object]]) -> Dict[str, object]:
    """Aggregate universal-gate telemetry rows into one summary payload."""
    run_rows = [row for row in rows if _row_kind(row) == 'run']
    plan_rows = [row for row in rows if _row_kind(row) == 'plan']
    claims = _build_frequency_rows(plan_rows, key='claimIds')
    principles = _build_frequency_rows(plan_rows, key='principleIds')
    proof_sets = _build_frequency_rows(plan_rows, key='proofSetIds')
    projections = _build_frequency_rows(plan_rows, key='projectionIds')
    construction_sets = _build_frequency_rows(plan_rows, key='constructionSetIds')
    return {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at_utc': utc_now_timestamp(),
        'summary': _build_run_summary(
            run_rows,
            plan_rows,
            principle_rows=principles,
        ),
        'source_breakdown': _build_run_breakdown(run_rows, key='source'),
        'stage_breakdown': _build_run_breakdown(run_rows, key='stage'),
        'failure_reasons': _build_reason_breakdown(run_rows),
        'claims': claims,
        'principles': principles,
        'proof_sets': proof_sets,
        'projections': projections,
        'construction_sets': construction_sets,
        'tightening_cues': _build_tightening_cues(plan_rows),
    }


def _row_kind(row: Dict[str, object]) -> str:
    """Normalize one telemetry/chronicle row into its logical event kind."""
    row_type = str(row.get('type') or '').strip()
    if row_type == 'kernel.chronicle':
        return str(row.get('entry_kind') or '').strip()
    if row_type == 'universal_gate.plan':
        return 'plan'
    if row_type == 'universal_gate.run':
        return 'run'
    if row_type == 'universal_gate.proof':
        return 'proof'
    return ''


def _build_run_summary(
    run_rows: List[Dict[str, object]],
    plan_rows: List[Dict[str, object]],
    *,
    principle_rows: List[Dict[str, object]],
) -> Dict[str, object]:
    """Build top-level run and plan summary counts."""
    success_count = 0
    failed_count = 0
    for row in run_rows:
        status = str(row.get('status') or '').strip()
        if status == 'success':
            success_count += 1
        elif status == 'failed':
            failed_count += 1
    run_count = len(run_rows)
    success_rate_pct = (
        round((float(success_count) / float(run_count) * 100.0), 2) if run_count else 0.0
    )
    return {
        'run_count': run_count,
        'success_count': success_count,
        'failed_count': failed_count,
        'success_rate_pct': success_rate_pct,
        'plan_count': len(plan_rows),
        'unique_source_count': len(_non_empty_tokens(run_rows, key='source')),
        'unique_stage_count': len(_non_empty_tokens(run_rows, key='stage')),
        'unique_principle_count': len(principle_rows),
    }


def _non_empty_tokens(rows: List[Dict[str, object]], *, key: str) -> List[str]:
    """Return sorted distinct non-empty tokens from rows."""
    tokens = {str(row.get(key) or '').strip() for row in rows if str(row.get(key) or '').strip()}
    return sorted(tokens)


def _build_run_breakdown(run_rows: List[Dict[str, object]], *, key: str) -> List[Dict[str, object]]:
    """Build one run breakdown by source or stage."""
    buckets: Dict[str, Dict[str, object]] = {}
    for row in run_rows:
        token = str(row.get(key) or '').strip() or 'unknown'
        bucket = buckets.setdefault(
            token,
            {
                key: token,
                'runs': 0,
                'success_count': 0,
                'failed_count': 0,
                'path_count': 0,
                'claim_count': 0,
                'proof_set_count': 0,
            },
        )
        bucket['runs'] = int(bucket['runs']) + 1
        if str(row.get('status') or '').strip() == 'success':
            bucket['success_count'] = int(bucket['success_count']) + 1
        elif str(row.get('status') or '').strip() == 'failed':
            bucket['failed_count'] = int(bucket['failed_count']) + 1
        bucket['path_count'] = int(bucket['path_count']) + _as_int(row.get('pathCount'))
        bucket['claim_count'] = int(bucket['claim_count']) + _as_int(row.get('claimCount'))
        bucket['proof_set_count'] = int(bucket['proof_set_count']) + _as_int(
            row.get('proofSetCount')
        )
    rows_out = list(buckets.values())
    rows_out.sort(key=lambda item: (-int(item.get('runs', 0)), str(item.get(key, ''))))
    return rows_out


def _build_reason_breakdown(run_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Build failure-reason frequency rows."""
    counts: Dict[str, int] = {}
    for row in run_rows:
        if str(row.get('status') or '').strip() != 'failed':
            continue
        token = str(row.get('reason') or '').strip() or 'unspecified'
        counts[token] = int(counts.get(token, 0)) + 1
    rows = [{'reason': reason, 'count': count} for reason, count in counts.items()]
    rows.sort(key=lambda item: (-int(item['count']), str(item['reason'])))
    return rows


def _build_frequency_rows(
    plan_rows: List[Dict[str, object]], *, key: str
) -> List[Dict[str, object]]:
    """Count frequency of identifiers emitted in plan rows."""
    counts: Dict[str, Dict[str, object]] = {}
    for row in plan_rows:
        source = str(row.get('source') or '').strip() or 'unknown'
        stage = str(row.get('stage') or '').strip() or 'unknown'
        values = row.get(key)
        if not isinstance(values, list):
            continue
        for raw in values:
            token = str(raw or '').strip()
            if not token:
                continue
            bucket = counts.setdefault(
                token,
                {
                    'id': token,
                    'count': 0,
                    'sources': set(),
                    'stages': set(),
                },
            )
            bucket['count'] = int(bucket['count']) + 1
            bucket['sources'].add(source)
            bucket['stages'].add(stage)
    rows = []
    for token, payload in counts.items():
        rows.append(
            {
                'id': token,
                'count': int(payload['count']),
                'sources': sorted(payload['sources']),
                'stages': sorted(payload['stages'], key=_stage_sort_key),
            }
        )
    rows.sort(key=lambda item: (-int(item['count']), str(item['id'])))
    return rows


def _build_tightening_cues(plan_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Build evidence rows for which proof sets deserve earlier evaluation."""
    proof_rows = _build_frequency_rows(plan_rows, key='proofSetIds')
    rows = []
    for item in proof_rows:
        rows.append(
            {
                'proof_set_id': str(item.get('id') or ''),
                'planned_runs': int(item.get('count', 0)),
                'earliest_observed_stage': _earliest_stage(item.get('stages') or []),
                'source_count': len(list(item.get('sources') or [])),
                'sources': list(item.get('sources') or []),
            }
        )
    rows.sort(
        key=lambda item: (
            -int(item.get('planned_runs', 0)),
            _stage_sort_key(str(item.get('earliest_observed_stage', ''))),
            str(item.get('proof_set_id', '')),
        )
    )
    return rows


def _earliest_stage(stages: Iterable[object]) -> str:
    """Return earliest observed stage by canonical order."""
    normalized = [str(stage or '').strip() for stage in stages if str(stage or '').strip()]
    if not normalized:
        return 'unknown'
    return sorted(normalized, key=_stage_sort_key)[0]


def _stage_sort_key(stage: str) -> int:
    """Return stable sort key for stage labels."""
    token = str(stage or '').strip()
    try:
        return _ORDERED_STAGES.index(token)
    except ValueError:
        return len(_ORDERED_STAGES)


def _as_int(value: object) -> int:
    """Coerce one telemetry numeric value to int."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON report payload."""
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _write_markdown(path: Path, markdown: str) -> None:
    """Write Markdown report payload."""
    write_text(
        path,
        markdown,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render Markdown summary report."""
    summary = payload.get('summary', {}) if isinstance(payload.get('summary'), dict) else {}
    lines = [
        '# Universal Gate Report',
        '',
        '- Generated at: {0}'.format(payload.get('generated_at_utc', '')),
        '- Runs: {0}'.format(int(summary.get('run_count', 0))),
        '- Success: {0}'.format(int(summary.get('success_count', 0))),
        '- Failed: {0}'.format(int(summary.get('failed_count', 0))),
        '- Success rate: {0}%'.format(summary.get('success_rate_pct', 0.0)),
        '',
        '## Run Summary',
        '',
        '| Metric | Value |',
        '| --- | --- |',
        '| Runs | {0} |'.format(int(summary.get('run_count', 0))),
        '| Successful runs | {0} |'.format(int(summary.get('success_count', 0))),
        '| Failed runs | {0} |'.format(int(summary.get('failed_count', 0))),
        '| Success rate | {0}% |'.format(summary.get('success_rate_pct', 0.0)),
        '| Plan events | {0} |'.format(int(summary.get('plan_count', 0))),
        '| Unique sources | {0} |'.format(int(summary.get('unique_source_count', 0))),
        '| Unique stages | {0} |'.format(int(summary.get('unique_stage_count', 0))),
        '| Unique principles | {0} |'.format(int(summary.get('unique_principle_count', 0))),
        '',
        '## By Source',
        '',
        _render_breakdown_table(payload.get('source_breakdown'), key='source'),
        '',
        '## By Stage',
        '',
        _render_breakdown_table(payload.get('stage_breakdown'), key='stage'),
        '',
        '## Failure Reasons',
        '',
        _render_reason_table(payload.get('failure_reasons')),
        '',
        '## Top Proof Sets',
        '',
        _render_frequency_table(payload.get('proof_sets')),
        '',
        '## Top Claims',
        '',
        _render_frequency_table(payload.get('claims')),
        '',
        '## Top Principles',
        '',
        _render_frequency_table(payload.get('principles')),
        '',
        '## Tightening Cues',
        '',
        _render_tightening_table(payload.get('tightening_cues')),
    ]
    return '\n'.join(lines).rstrip() + '\n'


def _render_breakdown_table(rows: object, *, key: str) -> str:
    """Render breakdown rows as Markdown table."""
    if not isinstance(rows, list) or not rows:
        return '_No data._'
    lines = [
        '| {0} | Runs | Success | Failed | Paths | Claims | Proof sets |'.format(
            'Source' if key == 'source' else 'Stage'
        ),
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        if not isinstance(row, dict):
            continue
        lines.append(
            '| {0} | {1} | {2} | {3} | {4} | {5} | {6} |'.format(
                row.get(key, 'unknown'),
                int(row.get('runs', 0)),
                int(row.get('success_count', 0)),
                int(row.get('failed_count', 0)),
                int(row.get('path_count', 0)),
                int(row.get('claim_count', 0)),
                int(row.get('proof_set_count', 0)),
            )
        )
    return '\n'.join(lines)


def _render_reason_table(rows: object) -> str:
    """Render failure-reason rows as Markdown table."""
    if not isinstance(rows, list) or not rows:
        return '_No failures observed._'
    lines = [
        '| Reason | Count |',
        '| --- | --- |',
    ]
    for row in rows:
        if not isinstance(row, dict):
            continue
        lines.append(
            '| {0} | {1} |'.format(
                row.get('reason', 'unspecified'),
                int(row.get('count', 0)),
            )
        )
    return '\n'.join(lines)


def _render_frequency_table(rows: object) -> str:
    """Render plan frequency rows as Markdown table."""
    if not isinstance(rows, list) or not rows:
        return '_No plan events observed._'
    lines = [
        '| Id | Count | Sources | Stages |',
        '| --- | --- | --- | --- |',
    ]
    for row in rows[:10]:
        if not isinstance(row, dict):
            continue
        lines.append(
            '| {0} | {1} | {2} | {3} |'.format(
                row.get('id', ''),
                int(row.get('count', 0)),
                ', '.join(list(row.get('sources') or [])) or 'none',
                ', '.join(list(row.get('stages') or [])) or 'none',
            )
        )
    return '\n'.join(lines)


def _render_tightening_table(rows: object) -> str:
    """Render tightening-cue rows as Markdown table."""
    if not isinstance(rows, list) or not rows:
        return '_No tightening cues yet._'
    lines = [
        '| Proof set | Planned runs | Earliest observed stage | Sources |',
        '| --- | --- | --- | --- |',
    ]
    for row in rows[:10]:
        if not isinstance(row, dict):
            continue
        lines.append(
            '| {0} | {1} | {2} | {3} |'.format(
                row.get('proof_set_id', ''),
                int(row.get('planned_runs', 0)),
                row.get('earliest_observed_stage', 'unknown'),
                ', '.join(list(row.get('sources') or [])) or 'none',
            )
        )
    return '\n'.join(lines)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
