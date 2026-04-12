#!/usr/bin/env python
"""Generate governance reflection reports from chronicle and active change routing."""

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

from di_effect_contracts.repo.chronicle_rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle_rows import chronicle_row_timestamp
from di_effect_contracts.repo.chronicle_rows import chronicle_row_tokens
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.chronicle_runtime import load_kernel_chronicle_rows
from di_effect_tooling.repo.governance_kernel.pivots import load_governance_kernel_profile
from di_effect_tooling.repo.governance_reporting_policy import (
    GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH,
)
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_REFLECTION_OUTPUT_MD_PATH
from di_effect_tooling.repo.openspec_change.routing import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing import read_change_routing_entries
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_routing_findings import routing_governance_findings_for_entries
from di_effect_tooling.repo.openspec_routing_findings import (
    routing_workspace_governance_findings_for_entries,
)
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.jsonio import utc_now_timestamp

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPORT_SCHEMA_VERSION = 2
DEFAULT_INSCRIPTION_LEDGER_PATH = Path('system/inscription_ledger.toml')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate governance reflection reports from chronicle and active change routing.',
    add_completion=False,
)

CHRONICLE_PATH_OPTION = typer.Option(
    None,
    '--chronicle-path',
    help='Chronicle JSONL path override.',
)

INSCRIPTION_LEDGER_OPTION = typer.Option(
    DEFAULT_INSCRIPTION_LEDGER_PATH,
    '--inscription-ledger',
    help='Inscription ledger anchor path.',
)

OUTPUT_JSON_OPTION = typer.Option(
    Path(GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH),
    '--output-json',
    help='Machine-readable reflection report path.',
)

OUTPUT_MARKDOWN_OPTION = typer.Option(
    Path(GOVERNANCE_REFLECTION_OUTPUT_MD_PATH),
    '--output-markdown',
    help='Markdown reflection report path.',
)

CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check whether reflection artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    chronicle_path: Optional[Path] = CHRONICLE_PATH_OPTION,
    inscription_ledger: Path = INSCRIPTION_LEDGER_OPTION,
    output_json: Path = OUTPUT_JSON_OPTION,
    output_markdown: Path = OUTPUT_MARKDOWN_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate governance reflection artifacts."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        chronicle_path=chronicle_path,
        inscription_ledger=inscription_ledger,
        output_json=output_json,
        output_markdown=output_markdown,
        check=check,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Generate or check chronicle reflection artifacts."""
    root = repo_root()
    chronicle_path = _resolve_chronicle_path(root, getattr(args, 'chronicle_path', None))
    inscription_ledger_path = _abs_path(root, Path(args.inscription_ledger))
    output_json = _abs_path(root, Path(args.output_json))
    output_markdown = _abs_path(root, Path(args.output_markdown))
    rows = load_kernel_chronicle_rows(chronicle_path)
    ledger_payload = _load_inscription_ledger(inscription_ledger_path)
    payload = _build_reflection_payload(
        rows,
        chronicle_path=chronicle_path,
        inscription_ledger_path=inscription_ledger_path,
        inscription_ledger_payload=ledger_payload,
    )
    markdown = _render_markdown(payload)
    if bool(getattr(args, 'check', False)):
        return _check_artifacts(
            payload, markdown, output_json=output_json, output_markdown=output_markdown
        )
    _write_artifacts(payload, markdown, output_json=output_json, output_markdown=output_markdown)
    emit_line(
        'Governance reflection generated: inscriptions={0} json={1} markdown={2}'.format(
            int(payload['summary']['unique_inscription_count']),
            output_json.as_posix(),
            output_markdown.as_posix(),
        )
    )
    return 0


def _resolve_chronicle_path(root: Path, override: Optional[Path]) -> Path:
    """Resolve the active chronicle path from CLI override or kernel registry."""
    if override is not None:
        return _abs_path(root, Path(override))
    profile = load_governance_kernel_profile(root)
    compiler = profile.get('compiler', {}) if isinstance(profile.get('compiler'), dict) else {}
    raw_path = str(compiler.get('chronicle_jsonl') or '').strip()
    if not raw_path:
        raise ValueError('Governance reflection chronicle path is not configured.')
    return _abs_path(root, Path(raw_path))


def _abs_path(root: Path, path: Path) -> Path:
    """Resolve one candidate path against repository root."""
    return path if path.is_absolute() else (root / path)


def _load_inscription_ledger(path: Path) -> Dict[str, object]:
    """Load the inscription ledger anchor with safe fallback."""
    if not path.exists():
        return {}
    try:
        payload = load_toml_mapping(path)
    except (OSError, TypeError, ValueError):
        return {}
    return payload


def _build_reflection_payload(
    rows: List[Dict[str, object]],
    *,
    chronicle_path: Path,
    inscription_ledger_path: Path,
    inscription_ledger_payload: Dict[str, object],
) -> Dict[str, object]:
    """Aggregate chronicle rows into one governance reflection payload."""
    root = repo_root()
    plan_rows = [row for row in rows if chronicle_entry_kind(row) == 'plan']
    run_rows = [row for row in rows if chronicle_entry_kind(row) == 'run']
    proof_rows = [row for row in rows if chronicle_entry_kind(row) == 'proof']
    entry_kind_rows = _build_entry_kind_rows(rows)
    transition_rows = _build_token_rows(rows, key='transition_ids')
    subject_rows = _build_token_rows(rows, key='subject_ids')
    pivot_rows = _build_token_rows(rows, key='pivot_ids')
    principle_rows = _build_token_rows(rows, key='principle_ids')
    proof_set_rows = _build_token_rows(rows, key='proof_set_ids')
    inscription_rows = _build_inscription_rows(plan_rows, run_rows)
    escape_rows = _build_escape_rows(run_rows)
    active_routing_entries = tuple(
        entry
        for entry in read_change_routing_entries(root)
        if entry.state == ACTIVE_CHANGE_STATE
    )
    active_governance_findings = _active_change_governance_findings(active_routing_entries)
    active_change_governance = _build_active_change_governance_payload(
        active_routing_entries,
        active_governance_findings,
    )
    ledger_truth = _mapping(inscription_ledger_payload.get('truth'))
    anchor_canonical_source = str(ledger_truth.get('canonical_source') or '').strip()
    chronicle_rel = (
        chronicle_path.relative_to(root).as_posix()
        if chronicle_path.is_absolute()
        else chronicle_path.as_posix()
    )
    anchor_matches_chronicle = anchor_canonical_source == chronicle_rel
    timestamps = [token for token in (chronicle_row_timestamp(row) for row in rows) if token]
    return {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at_utc': utc_now_timestamp(),
        'source': {
            'chronicle_path': chronicle_rel,
            'chronicle_exists': chronicle_path.exists(),
            'inscription_ledger_path': inscription_ledger_path.relative_to(repo_root()).as_posix()
            if inscription_ledger_path.is_absolute()
            else inscription_ledger_path.as_posix(),
            'anchor_canonical_source': anchor_canonical_source,
            'anchor_matches_chronicle': anchor_matches_chronicle,
        },
        'summary': {
            'entry_count': len(rows),
            'plan_count': len(plan_rows),
            'run_count': len(run_rows),
            'proof_count': len(proof_rows),
            'returned_to_deep_count': sum(
                1 for row in run_rows if bool(row.get('returned_to_deep'))
            ),
            'unique_transition_count': len(transition_rows),
            'unique_subject_count': len(subject_rows),
            'unique_pivot_count': len(pivot_rows),
            'unique_principle_count': len(principle_rows),
            'unique_proof_set_count': len(proof_set_rows),
            'unique_inscription_count': len(inscription_rows),
            'active_change_entry_count': int(active_change_governance['summary']['entry_count']),
            'active_change_subject_count': int(
                active_change_governance['summary']['subject_count']
            ),
            'active_change_governance_finding_count': int(
                active_change_governance['summary']['governance_finding_count']
            ),
            'latest_recorded_at_utc': max(timestamps) if timestamps else '',
        },
        'entry_kinds': entry_kind_rows,
        'escape_reasons': escape_rows,
        'transition_ids': transition_rows,
        'subject_ids': subject_rows,
        'pivot_ids': pivot_rows,
        'principle_ids': principle_rows,
        'proof_set_ids': proof_set_rows,
        'active_change_governance': active_change_governance,
        'inscriptions': inscription_rows,
    }


def _mapping(value: object) -> Dict[str, object]:
    """Return a dict payload or an empty mapping."""
    return value if isinstance(value, dict) else {}


def _active_change_governance_findings(
    entries: tuple[ChangeRoutingEntry, ...],
) -> tuple[OpenSpecRoutingFinding, ...]:
    """Return active routing governance findings, including workspace overlap checks."""
    findings = list(routing_governance_findings_for_entries(entries))
    findings.extend(routing_workspace_governance_findings_for_entries(entries))
    return tuple(findings)


def _build_active_change_governance_payload(
    entries: tuple[ChangeRoutingEntry, ...],
    findings: tuple[OpenSpecRoutingFinding, ...],
) -> Dict[str, object]:
    """Build the active-change governance reflection payload."""
    subject_rows = _build_active_subject_rows(entries)
    reuse_rows = _build_active_reuse_rows(entries)
    finding_rows = _build_governance_finding_rows(findings)
    return {
        'summary': {
            'entry_count': len(entries),
            'subject_count': len(subject_rows),
            'reuse_decision_count': len(reuse_rows),
            'governance_finding_count': len(finding_rows),
            'blocking_governance_finding_count': sum(
                1 for finding in findings if finding.is_blocking
            ),
        },
        'subjects': subject_rows,
        'reuse_decisions': reuse_rows,
        'governance_findings': finding_rows,
    }


def _build_active_subject_rows(
    entries: tuple[ChangeRoutingEntry, ...],
) -> List[Dict[str, object]]:
    """Build one grouped subject table for active routing entries."""
    buckets: Dict[str, Dict[str, object]] = {}
    for entry in entries:
        subject = str(entry.subject or '').strip()
        if not subject:
            continue
        bucket = buckets.setdefault(
            subject,
            {
                'subject': subject,
                'count': 0,
                'change_names': set(),
                'owners': set(),
                'reuse_decisions': set(),
                'sections': set(),
                'capabilities': set(),
                'proposal_paths': set(),
            },
        )
        bucket['count'] = int(bucket['count']) + 1
        bucket['change_names'].add(entry.change_name)
        bucket['owners'].add(_owner_token(entry))
        if entry.reuse:
            bucket['reuse_decisions'].add(entry.reuse)
        bucket['sections'].add(entry.section)
        bucket['capabilities'].add(entry.capability)
        bucket['proposal_paths'].add(entry.proposal_path)
    rows_out = []
    for bucket in buckets.values():
        rows_out.append(
            {
                'subject': str(bucket['subject']),
                'count': int(bucket['count']),
                'change_names': sorted(bucket['change_names']),
                'owners': sorted(bucket['owners']),
                'reuse_decisions': sorted(bucket['reuse_decisions']),
                'sections': sorted(bucket['sections']),
                'capabilities': sorted(bucket['capabilities']),
                'proposal_paths': sorted(bucket['proposal_paths']),
            }
        )
    return _sorted_rows(rows_out, key='subject')


def _build_active_reuse_rows(
    entries: tuple[ChangeRoutingEntry, ...],
) -> List[Dict[str, object]]:
    """Build one grouped reuse-decision table for active routing entries."""
    buckets: Dict[str, Dict[str, object]] = {}
    for entry in entries:
        reuse = str(entry.reuse or '').strip() or 'missing'
        bucket = buckets.setdefault(
            reuse,
            {
                'reuse': reuse,
                'count': 0,
                'subjects': set(),
                'change_names': set(),
                'owners': set(),
                'sections': set(),
                'capabilities': set(),
            },
        )
        bucket['count'] = int(bucket['count']) + 1
        if entry.subject:
            bucket['subjects'].add(entry.subject)
        bucket['change_names'].add(entry.change_name)
        bucket['owners'].add(_owner_token(entry))
        bucket['sections'].add(entry.section)
        bucket['capabilities'].add(entry.capability)
    rows_out = []
    for bucket in buckets.values():
        rows_out.append(
            {
                'reuse': str(bucket['reuse']),
                'count': int(bucket['count']),
                'subjects': sorted(bucket['subjects']),
                'change_names': sorted(bucket['change_names']),
                'owners': sorted(bucket['owners']),
                'sections': sorted(bucket['sections']),
                'capabilities': sorted(bucket['capabilities']),
            }
        )
    return _sorted_rows(rows_out, key='reuse')


def _build_governance_finding_rows(
    findings: tuple[OpenSpecRoutingFinding, ...],
) -> List[Dict[str, object]]:
    """Render routing findings into stable machine-readable rows."""
    rows = [
        {
            'severity': finding.severity,
            'code': finding.code,
            'change_name': finding.change_name,
            'proposal_path': finding.proposal_path,
            'capability': finding.capability,
            'normalized_capability': finding.normalized_capability,
            'message': finding.message,
        }
        for finding in findings
    ]
    return sorted(
        rows,
        key=lambda row: (
            0 if str(row.get('severity')) == 'error' else 1,
            str(row.get('change_name', '')),
            str(row.get('code', '')),
            str(row.get('capability', '')),
        ),
    )


def _owner_token(entry: ChangeRoutingEntry) -> str:
    """Return the stable owner token for one routing entry."""
    normalized = str(entry.normalized_capability or '').strip()
    if normalized:
        return normalized
    return str(entry.capability or '').strip()


def _build_entry_kind_rows(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Count chronicle rows by entry kind."""
    buckets: Dict[str, Dict[str, object]] = {}
    for row in rows:
        kind = chronicle_entry_kind(row) or 'unknown'
        bucket = buckets.setdefault(
            kind,
            {
                'entry_kind': kind,
                'count': 0,
                'latest_recorded_at_utc': '',
            },
        )
        bucket['count'] = int(bucket['count']) + 1
        timestamp = chronicle_row_timestamp(row)
        if timestamp and str(bucket['latest_recorded_at_utc'] or '') < timestamp:
            bucket['latest_recorded_at_utc'] = timestamp
    return _sorted_rows(buckets.values(), key='entry_kind')


def _build_token_rows(rows: List[Dict[str, object]], *, key: str) -> List[Dict[str, object]]:
    """Build frequency rows for one list-valued chronicle field."""
    buckets: Dict[str, Dict[str, object]] = {}
    for row in rows:
        entry_kind = chronicle_entry_kind(row)
        stage = str(row.get('stage') or '').strip()
        timestamp = chronicle_row_timestamp(row)
        for token in chronicle_row_tokens(row, key=key):
            if not token:
                continue
            bucket = buckets.setdefault(
                token,
                {
                    'id': token,
                    'count': 0,
                    'entry_kinds': set(),
                    'stages': set(),
                    'latest_recorded_at_utc': '',
                },
            )
            bucket['count'] = int(bucket['count']) + 1
            if entry_kind:
                bucket['entry_kinds'].add(entry_kind)
            if stage:
                bucket['stages'].add(stage)
            if timestamp and str(bucket['latest_recorded_at_utc'] or '') < timestamp:
                bucket['latest_recorded_at_utc'] = timestamp
    rows_out: List[Dict[str, object]] = []
    for bucket in buckets.values():
        rows_out.append(
            {
                'id': str(bucket['id']),
                'count': int(bucket['count']),
                'entry_kinds': sorted(bucket['entry_kinds']),
                'stages': sorted(bucket['stages']),
                'latest_recorded_at_utc': str(bucket['latest_recorded_at_utc'] or ''),
            }
        )
    return _sorted_rows(rows_out, key='id')


def _build_inscription_rows(
    plan_rows: List[Dict[str, object]],
    run_rows: List[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Build one inscription reflection table from plan/run chronicle rows."""
    buckets: Dict[str, Dict[str, object]] = {}
    for row in plan_rows:
        _accumulate_inscriptions(buckets, row, count_key='planned_count')
    for row in run_rows:
        _accumulate_inscriptions(buckets, row, count_key='run_count')
    rows_out: List[Dict[str, object]] = []
    for ref, bucket in buckets.items():
        planned_count = int(bucket['planned_count'])
        run_count = int(bucket['run_count'])
        rows_out.append(
            {
                'ref': ref,
                'count': planned_count + run_count,
                'planned_count': planned_count,
                'run_count': run_count,
                'transition_ids': sorted(bucket['transition_ids']),
                'subject_ids': sorted(bucket['subject_ids']),
                'pivot_ids': sorted(bucket['pivot_ids']),
                'claim_ids': sorted(bucket['claim_ids']),
                'stages': sorted(bucket['stages']),
                'latest_recorded_at_utc': str(bucket['latest_recorded_at_utc'] or ''),
            }
        )
    return _sorted_rows(rows_out, key='ref')


def _accumulate_inscriptions(
    buckets: Dict[str, Dict[str, object]],
    row: Dict[str, object],
    *,
    count_key: str,
) -> None:
    """Accumulate one plan/run row into inscription buckets."""
    refs = row.get('inscription_refs')
    if not isinstance(refs, list):
        return
    timestamp = chronicle_row_timestamp(row)
    stage = str(row.get('stage') or '').strip()
    transition_ids = chronicle_row_tokens(row, key='transition_ids')
    subject_ids = chronicle_row_tokens(row, key='subject_ids')
    pivot_ids = chronicle_row_tokens(row, key='pivot_ids')
    claim_ids = chronicle_row_tokens(row, key='claim_ids')
    for raw in refs:
        ref = str(raw or '').strip()
        if not ref:
            continue
        bucket = buckets.setdefault(
            ref,
            {
                'planned_count': 0,
                'run_count': 0,
                'transition_ids': set(),
                'subject_ids': set(),
                'pivot_ids': set(),
                'claim_ids': set(),
                'stages': set(),
                'latest_recorded_at_utc': '',
            },
        )
        bucket[count_key] = int(bucket[count_key]) + 1
        bucket['transition_ids'].update(transition_ids)
        bucket['subject_ids'].update(subject_ids)
        bucket['pivot_ids'].update(pivot_ids)
        bucket['claim_ids'].update(claim_ids)
        if stage:
            bucket['stages'].add(stage)
        if timestamp and str(bucket['latest_recorded_at_utc'] or '') < timestamp:
            bucket['latest_recorded_at_utc'] = timestamp


def _build_escape_rows(run_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Build one failure/escape summary from run rows."""
    buckets: Dict[str, Dict[str, object]] = {}
    for row in run_rows:
        if not bool(row.get('returned_to_deep')):
            continue
        reason = str(row.get('reason') or '').strip() or 'unspecified'
        stage = str(row.get('stage') or '').strip()
        source = str(row.get('source') or '').strip()
        bucket = buckets.setdefault(
            reason,
            {
                'reason': reason,
                'count': 0,
                'stages': set(),
                'sources': set(),
            },
        )
        bucket['count'] = int(bucket['count']) + 1
        if stage:
            bucket['stages'].add(stage)
        if source:
            bucket['sources'].add(source)
    rows_out: List[Dict[str, object]] = []
    for bucket in buckets.values():
        rows_out.append(
            {
                'reason': str(bucket['reason']),
                'count': int(bucket['count']),
                'stages': sorted(bucket['stages']),
                'sources': sorted(bucket['sources']),
            }
        )
    return _sorted_rows(rows_out, key='reason')


def _sorted_rows(rows: Iterable[Dict[str, object]], *, key: str) -> List[Dict[str, object]]:
    """Return rows sorted by count desc then stable key."""
    return sorted(
        rows,
        key=lambda row: (-int(row.get('count', 0)), str(row.get(key, ''))),
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render the governance reflection payload as Markdown."""
    source = _mapping(payload.get('source'))
    summary = _mapping(payload.get('summary'))
    active_change_governance = _mapping(payload.get('active_change_governance'))
    active_summary = _mapping(active_change_governance.get('summary'))
    lines = [
        '# Governance Reflection Report',
        '',
        '- Generated at (UTC): {0}'.format(payload.get('generated_at_utc', '')),
        '- Chronicle path: `{0}`'.format(source.get('chronicle_path', '')),
        '- Chronicle exists: {0}'.format('yes' if source.get('chronicle_exists') else 'no'),
        '- Inscription ledger anchor: `{0}`'.format(source.get('inscription_ledger_path', '')),
        '- Anchor canonical source: `{0}`'.format(source.get('anchor_canonical_source', '')),
        '- Anchor matches chronicle: {0}'.format(
            'yes' if source.get('anchor_matches_chronicle') else 'no'
        ),
        '- Chronicle entries: {0}'.format(summary.get('entry_count', 0)),
        '- Plan rows: {0}'.format(summary.get('plan_count', 0)),
        '- Run rows: {0}'.format(summary.get('run_count', 0)),
        '- Proof rows: {0}'.format(summary.get('proof_count', 0)),
        '- Returned to deep: {0}'.format(summary.get('returned_to_deep_count', 0)),
        '- Unique transitions: {0}'.format(summary.get('unique_transition_count', 0)),
        '- Unique subjects: {0}'.format(summary.get('unique_subject_count', 0)),
        '- Unique inscriptions: {0}'.format(summary.get('unique_inscription_count', 0)),
        '- Active change routing entries: {0}'.format(active_summary.get('entry_count', 0)),
        '- Active change subjects: {0}'.format(active_summary.get('subject_count', 0)),
        '- Active change governance findings: {0}'.format(
            active_summary.get('governance_finding_count', 0)
        ),
        '',
        '## Entry Kinds',
        '',
    ]
    lines.extend(
        _render_table(
            headers=('entry_kind', 'count', 'latest_recorded_at_utc'),
            rows=payload.get('entry_kinds'),
            empty_message='No chronicle entries were found.',
        )
    )
    lines.extend(['', '## Escape Reasons', ''])
    lines.extend(
        _render_table(
            headers=('reason', 'count', 'stages', 'sources'),
            rows=payload.get('escape_reasons'),
            empty_message='No returned-to-deep runs were found.',
        )
    )
    lines.extend(['', '## Top Transitions', ''])
    lines.extend(
        _render_table(
            headers=('id', 'count', 'entry_kinds', 'stages'),
            rows=payload.get('transition_ids'),
            empty_message='No transition ids were observed.',
        )
    )
    lines.extend(['', '## Top Subjects', ''])
    lines.extend(
        _render_table(
            headers=('id', 'count', 'entry_kinds', 'stages'),
            rows=payload.get('subject_ids'),
            empty_message='No subject ids were observed.',
        )
    )
    lines.extend(['', '## Top Pivots', ''])
    lines.extend(
        _render_table(
            headers=('id', 'count', 'entry_kinds', 'stages'),
            rows=payload.get('pivot_ids'),
            empty_message='No pivot ids were observed.',
        )
    )
    lines.extend(['', '## Top Principles', ''])
    lines.extend(
        _render_table(
            headers=('id', 'count', 'entry_kinds', 'stages'),
            rows=payload.get('principle_ids'),
            empty_message='No principle ids were observed.',
        )
    )
    lines.extend(['', '## Top Proof Sets', ''])
    lines.extend(
        _render_table(
            headers=('id', 'count', 'entry_kinds', 'stages'),
            rows=payload.get('proof_set_ids'),
            empty_message='No proof-set ids were observed.',
        )
    )
    lines.extend(['', '## Active Change Subjects', ''])
    lines.extend(
        _render_table(
            headers=('subject', 'count', 'change_names', 'owners', 'reuse_decisions'),
            rows=active_change_governance.get('subjects'),
            empty_message='No active change subjects were observed.',
        )
    )
    lines.extend(['', '## Active Reuse Decisions', ''])
    lines.extend(
        _render_table(
            headers=('reuse', 'count', 'subjects', 'change_names', 'owners'),
            rows=active_change_governance.get('reuse_decisions'),
            empty_message='No active reuse decisions were observed.',
        )
    )
    lines.extend(['', '## Active Change Governance Findings', ''])
    lines.extend(
        _render_table(
            headers=('severity', 'code', 'change_name', 'capability', 'message'),
            rows=active_change_governance.get('governance_findings'),
            empty_message='No active change governance findings were observed.',
        )
    )
    lines.extend(['', '## Proposed Inscriptions', ''])
    lines.extend(
        _render_table(
            headers=(
                'ref',
                'planned_count',
                'run_count',
                'transition_ids',
                'subject_ids',
                'claim_ids',
                'stages',
            ),
            rows=payload.get('inscriptions'),
            empty_message='No inscription refs were observed in plan/run rows.',
        )
    )
    return '\n'.join(lines).strip() + '\n'


def _render_table(
    *,
    headers: Iterable[str],
    rows: object,
    empty_message: str,
) -> List[str]:
    """Render one markdown table or one empty-state sentence."""
    header_list = [str(header) for header in headers]
    row_list = rows if isinstance(rows, list) else []
    if not row_list:
        return [empty_message]
    lines = [
        '| ' + ' | '.join(header_list) + ' |',
        '| ' + ' | '.join('---' for _ in header_list) + ' |',
    ]
    for row in row_list:
        if not isinstance(row, dict):
            continue
        cells = [_table_cell(row.get(header)) for header in header_list]
        lines.append('| ' + ' | '.join(cells) + ' |')
    return lines


def _table_cell(value: object) -> str:
    """Render one markdown table cell."""
    if isinstance(value, list):
        return ', '.join(str(item) for item in value) if value else 'none'
    token = str(value or '').strip()
    return token if token else 'none'


def _write_artifacts(
    payload: Dict[str, object],
    markdown: str,
    *,
    output_json: Path,
    output_markdown: Path,
) -> None:
    """Write reflection JSON and Markdown artifacts."""
    json_path = ensure_output_file(output_json)
    markdown_path = ensure_output_file(output_markdown)
    write_json_document(
        json_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )
    write_text(markdown_path, markdown, encoding='utf-8')


def _check_artifacts(
    payload: Dict[str, object],
    markdown: str,
    *,
    output_json: Path,
    output_markdown: Path,
) -> int:
    """Check reflection JSON and Markdown artifacts without writing changes."""
    expected_json = _normalize_json_for_compare(
        dump_json_document(payload, indent=2, sort_keys=True) + '\n'
    )
    expected_markdown = _normalize_markdown_for_compare(markdown)
    mismatches = []
    current_json = _normalize_json_for_compare(
        read_text(output_json, encoding='utf-8') if output_json.exists() else ''
    )
    current_markdown = _normalize_markdown_for_compare(
        read_text(output_markdown, encoding='utf-8')
        if output_markdown.exists()
        else ''
    )
    if current_json != expected_json:
        mismatches.append(output_json.as_posix())
    if current_markdown != expected_markdown:
        mismatches.append(output_markdown.as_posix())
    if mismatches:
        emit_line('Governance reflection artifacts are out of date:')
        for path in mismatches:
            emit_line('- {0}'.format(path))
        return 1
    emit_line('Governance reflection artifacts are up to date.')
    return 0


def _normalize_json_for_compare(content: str) -> str:
    """Normalize JSON content while ignoring report generation time."""
    if not content.strip():
        return ''
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return ''
    if not isinstance(payload, dict):
        return ''
    payload.pop('generated_at_utc', None)
    return dump_json_document(payload, indent=2, sort_keys=True) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown content while ignoring generated-at noise."""
    lines = []
    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        if line.startswith('- Generated at (UTC):'):
            continue
        if not line:
            continue
        lines.append(line)
    return '\n'.join(lines).strip() + '\n' if lines else ''


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
