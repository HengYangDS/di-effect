"""Compile or explicitly execute a governance proof plan for changed paths."""

# ============================================================================
# Imports
# ============================================================================

import json
import shlex
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_kernel.api import compile_governance_plan
from di_effect_tooling.repo.governance_kernel.api import normalize_governance_path
from di_effect_tooling.repo.governance_kernel.support import load_governance_kernel_profile
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_TELEMETRY_JSONL = 'var/system/telemetry.jsonl'
CHRONICLE_TAO_REF = 'system/tao.md'
SUCCESS_ESCAPE_DISTANCE = 0
FAILURE_ESCAPE_DISTANCE = 3
SYSTEM_PIVOT_PATH = 'system/pivots.toml'
SYSTEM_PIVOT_EXTRA_PROOF_IDS = (
    'kernel-bootstrap-validate',
    'principle-coverage-validate',
    'principle-registry-validate',
)
CLAIM_TO_PIVOT_ID = {
    'kernel-governance': 'repo.kernel',
    'openspec-truth': 'repo.openspec',
    'mcp-assembly': 'repo.mcp',
    'work-control': 'repo.work',
    'runtime-shells': 'repo.runtime',
    'collaboration-runtime': 'repo.collaboration',
    'docos-governance': 'repo.docs',
    'repoos-governance': 'repo.policy',
    'proof-fabric': 'repo.proof',
    'capability-landscape': 'repo.capability',
}
_ORDERED_STAGES = ('scaffold', 'edit', 'commit', 'push', 'ci_fast', 'ci_full', 'scheduled')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Compile or explicitly execute a governance proof plan for changed paths.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to route (defaults to git diff).',
)

STAGE_OPTION = typer.Option(
    'commit',
    '--stage',
    help='Governance stage to compile.',
)

BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Git base ref for diff when no explicit paths are provided.',
)

HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Git head ref for diff when no explicit paths are provided.',
)

ALL_OPTION = typer.Option(
    False,
    '--all',
    help='Compile against all tracked and untracked repo files.',
)

PLAN_JSON_OPTION = typer.Option(
    None,
    '--plan-json',
    help='Plan JSON output path override.',
)

TELEMETRY_JSONL_OPTION = typer.Option(
    None,
    '--telemetry-jsonl',
    '--chronicle-jsonl',
    help='Telemetry JSONL output path override. `--chronicle-jsonl` remains as a compatibility alias.',
)

SOURCE_OPTION = typer.Option(
    'manual_cli',
    '--source',
    help='Caller source label for telemetry (for example: hook_pre_commit, hook_pre_push, ci_pipeline).',
)

EXECUTE_OPTION = typer.Option(
    False,
    '--execute',
    help='Execute selected proof-set commands after plan compilation.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    stage: str = STAGE_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    all_paths: bool = ALL_OPTION,
    plan_json: Optional[str] = PLAN_JSON_OPTION,
    telemetry_jsonl: Optional[str] = TELEMETRY_JSONL_OPTION,
    source: str = SOURCE_OPTION,
    execute: bool = EXECUTE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Compile one governance plan and optionally execute its proof commands."""
    args = SimpleNamespace(
        paths=paths,
        stage=stage,
        base=base,
        head=head,
        all_paths=all_paths,
        plan_json=plan_json,
        telemetry_jsonl=telemetry_jsonl,
        source=source,
        execute=execute,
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
    """Compile the universal gate plan and optionally execute it."""
    root = repo_root()
    profile = load_governance_kernel_profile(root)
    compiler = profile.get('compiler', {}) if isinstance(profile.get('compiler'), dict) else {}
    plan_json_path = _resolve_output_path(root, args.plan_json, compiler.get('plan_json'))
    telemetry_path = _resolve_output_path(
        root,
        _resolve_telemetry_output_override(args),
        compiler.get('telemetry_jsonl')
        or compiler.get('chronicle_jsonl')
        or DEFAULT_TELEMETRY_JSONL,
    )
    source = _resolve_source(getattr(args, 'source', None))
    plan: Optional[Dict[str, object]] = None
    try:
        paths = _resolve_paths(args, root)
        if paths is None:
            _append_run_chronicle(
                telemetry_path,
                stage=args.stage,
                source=source,
                mode='observe',
                judgment='failed',
                reason='changed_path_resolution_failed',
                inscription_refs=(),
            )
            emit_line('Unable to resolve changed paths from git diff.')
            return 1
        plan = compile_governance_plan(profile, paths, stage=args.stage)
        mode = 'execute' if bool(getattr(args, 'execute', False)) else 'observe'
        plan['mode'] = mode
        _enrich_plan_payload(plan, profile=profile)
        _write_plan(plan_json_path, plan)
        _append_plan_chronicle(telemetry_path, plan, source=source)
        if mode == 'execute':
            code, detail = _execute_proof_sets(plan, root, telemetry_path, source=source)
            _append_run_chronicle(
                telemetry_path,
                stage=str(plan.get('stage') or args.stage),
                source=source,
                mode=mode,
                judgment='success' if code == 0 else 'failed',
                reason='' if code == 0 else 'proof_command_failed',
                plan=plan,
                inscription_refs=_plan_inscription_refs(plan),
                detail=detail,
            )
            _emit_summary(plan, plan_json_path, telemetry_path, source=source)
            if code != 0:
                emit_line('Universal gate proof execution failed: {0}'.format(detail))
            return code
        _append_run_chronicle(
            telemetry_path,
            stage=str(plan.get('stage') or args.stage),
            source=source,
            mode=mode,
            judgment='success',
            reason='',
            plan=plan,
            inscription_refs=_plan_inscription_refs(plan),
        )
        _emit_summary(plan, plan_json_path, telemetry_path, source=source)
        return 0
    except Exception as exc:  # noqa: BLE001 - CLI should emit stable failure telemetry
        _append_run_chronicle(
            telemetry_path,
            stage=str(getattr(args, 'stage', '') or ''),
            source=source,
            mode='execute' if bool(getattr(args, 'execute', False)) else 'observe',
            judgment='failed',
            reason='unexpected_error',
            plan=plan,
            inscription_refs=_plan_inscription_refs(plan),
            detail=str(exc),
        )
        emit_line('Universal gate failed: {0}'.format(exc))
        return 1


def _resolve_paths(args: SimpleNamespace, root: Path) -> Optional[List[str]]:
    """Resolve target paths from explicit input, git diff, or full repo scan."""
    raw_paths = list(args.paths or [])
    if getattr(args, 'all_paths', False):
        all_paths = _all_repo_paths(root)
        if all_paths is None:
            return None
        return all_paths
    if raw_paths:
        return [_normalize_explicit_path(root, item) for item in raw_paths]
    changed = git_changed_files(root, args.base, args.head)
    if changed is None:
        return None
    return [normalize_governance_path(item) for item in changed]


def _all_repo_paths(root: Path) -> Optional[List[str]]:
    """Return all tracked and untracked repo paths via git."""
    result = run_command(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    paths = []
    seen = set()
    for raw in str(result.stdout or '').splitlines():
        token = normalize_governance_path(raw)
        if not token or token in seen:
            continue
        seen.add(token)
        paths.append(token)
    return paths


def _normalize_explicit_path(root: Path, path: Path) -> str:
    """Normalize one explicit CLI path to repo-relative form."""
    candidate = path if path.is_absolute() else (root / path)
    try:
        resolved = candidate.resolve()
    except OSError:
        resolved = candidate
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return normalize_governance_path(path.as_posix())


def _resolve_output_path(root: Path, override: Optional[str], configured: object) -> Path:
    """Resolve one output path from CLI override or profile default."""
    raw = str(override or configured or '').strip()
    if not raw:
        raise ValueError('Universal gate output path is not configured.')
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _write_plan(path: Path, plan: dict) -> None:
    """Persist the observe-mode plan JSON."""
    write_text(
        path,
        json.dumps(plan, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _enrich_plan_payload(plan: Dict[str, object], *, profile: Dict[str, object]) -> None:
    """Add compatibility aliases and selective proof recovery to one plan payload."""
    _augment_system_pivot_proofs(plan, profile=profile)
    plan['generated_at_utc'] = plan.get('generatedAtUtc')
    plan['resolved_paths'] = list(plan.get('resolvedPaths', []))
    plan['pivots'] = [{'id': pivot_id} for pivot_id in _pivot_ids_for_plan(plan)]
    plan['proof_sets'] = list(plan.get('proofSets', []))
    plan['projection_sets'] = list(plan.get('projections', []))
    plan['construction_sets'] = list(plan.get('constructionSets', []))
    summary = plan.get('summary')
    if isinstance(summary, dict):
        summary['proofSetCount'] = len(plan.get('proofSets', []))
        summary['projectionCount'] = len(plan.get('projections', []))
        summary['constructionSetCount'] = len(plan.get('constructionSets', []))


def _augment_system_pivot_proofs(plan: Dict[str, object], *, profile: Dict[str, object]) -> None:
    """Recover the missing kernel proof trio for pivot-native system surfaces."""
    paths = plan.get('paths', [])
    if not isinstance(paths, list) or SYSTEM_PIVOT_PATH not in paths:
        return
    proof_rows = plan.get('proofSets')
    if not isinstance(proof_rows, list):
        return
    raw_proof_sets = profile.get('proof_sets')
    if not isinstance(raw_proof_sets, dict):
        return
    existing = {str(item.get('id') or '').strip() for item in proof_rows if isinstance(item, dict)}
    for proof_id in SYSTEM_PIVOT_EXTRA_PROOF_IDS:
        if proof_id in existing:
            continue
        payload = raw_proof_sets.get(proof_id)
        if not isinstance(payload, dict):
            continue
        proof_rows.append(_plan_proof_row(proof_id, payload))
        existing.add(proof_id)
    proof_rows.sort(key=_proof_row_sort_key)


def _plan_proof_row(proof_id: str, payload: Dict[str, object]) -> Dict[str, object]:
    """Return one plan-form proof-set row from profile payload."""
    return {
        'id': str(proof_id or '').strip(),
        'description': str(payload.get('description') or ''),
        'earliestStage': str(payload.get('earliest_stage') or ''),
        'supportsChangedOnly': bool(payload.get('supports_changed_only')),
        'runtimeRequirement': str(payload.get('runtime_requirement') or ''),
        'pathScopes': list(payload.get('path_scopes', []))
        if isinstance(payload.get('path_scopes'), list)
        else [],
        'commands': list(payload.get('commands', []))
        if isinstance(payload.get('commands'), list)
        else [],
    }


def _proof_row_sort_key(row: object) -> Tuple[int, str]:
    """Sort plan proof rows by stage and stable identifier."""
    if not isinstance(row, dict):
        return (len(_ORDERED_STAGES), '')
    stage = str(row.get('earliestStage') or '').strip()
    try:
        stage_index = _ORDERED_STAGES.index(stage)
    except ValueError:
        stage_index = len(_ORDERED_STAGES)
    return (stage_index, str(row.get('id') or '').strip())


def _pivot_ids_for_plan(plan: Dict[str, object]) -> List[str]:
    """Resolve ordered pivot ids from the plan claim set."""
    claims = plan.get('claims')
    if not isinstance(claims, list):
        return []
    ordered: List[str] = []
    seen = set()
    for item in claims:
        if not isinstance(item, dict):
            continue
        claim_id = str(item.get('id') or '').strip()
        if not claim_id:
            continue
        pivot_id = CLAIM_TO_PIVOT_ID.get(claim_id, claim_id if claim_id.startswith('repo.') else '')
        if not pivot_id or pivot_id in seen:
            continue
        seen.add(pivot_id)
        ordered.append(pivot_id)
    return ordered


def _plan_row_ids(plan: Optional[Dict[str, object]], alias_key: str, legacy_key: str) -> List[str]:
    """Return ordered ids from one plan row collection."""
    if not isinstance(plan, dict):
        return []
    rows = plan.get(alias_key)
    if not isinstance(rows, list):
        rows = plan.get(legacy_key)
    if not isinstance(rows, list):
        return []
    values = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return values


def _plan_inscription_refs(plan: Optional[Dict[str, object]]) -> List[str]:
    """Return the plan inscription refs used by chronicle run rows."""
    if not isinstance(plan, dict):
        return []
    paths = plan.get('paths')
    if not isinstance(paths, list):
        return []
    return [str(path).strip() for path in paths if str(path).strip()]


def _append_jsonl_event(path: Path, event: Dict[str, object]) -> None:
    """Append one JSON event row to the output file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(event, sort_keys=True) + '\n')


def _chronicle_base_event(
    plan: Optional[Dict[str, object]],
    *,
    source: str,
    entry_kind: str,
    mode: str,
) -> Dict[str, object]:
    """Build one chronicle event skeleton with compatibility aliases."""
    claim_ids = _plan_row_ids(plan, 'claims', 'claims')
    principle_ids = _plan_row_ids(plan, 'principles', 'principles')
    proof_set_ids = _plan_row_ids(plan, 'proof_sets', 'proofSets')
    projection_ids = _plan_row_ids(plan, 'projection_sets', 'projections')
    construction_set_ids = _plan_row_ids(plan, 'construction_sets', 'constructionSets')
    pivot_ids = _plan_row_ids(plan, 'pivots', 'pivots')
    stage = str(plan.get('stage') or '').strip() if isinstance(plan, dict) else ''
    payload = {
        'type': 'kernel.chronicle',
        'entry_kind': str(entry_kind or '').strip(),
        'legacy_type': 'universal_gate.{0}'.format(entry_kind),
        'recorded_at_utc': _utc_now(),
        'generatedAtUtc': plan.get('generatedAtUtc') if isinstance(plan, dict) else '',
        'mode': str(mode or '').strip() or 'observe',
        'stage': stage,
        'source': source,
        'tao_ref': CHRONICLE_TAO_REF,
        'claimIds': claim_ids,
        'principleIds': principle_ids,
        'proofSetIds': proof_set_ids,
        'projectionIds': projection_ids,
        'constructionSetIds': construction_set_ids,
        'pivot_ids': pivot_ids,
        'principle_ids': principle_ids,
        'proof_set_ids': proof_set_ids,
        'projection_ids': projection_ids,
        'construction_set_ids': construction_set_ids,
        'measure_ids': list(proof_set_ids),
    }
    if isinstance(plan, dict):
        payload['paths'] = _plan_inscription_refs(plan)
    return payload


def _append_plan_chronicle(path: Path, plan: Dict[str, object], *, source: str) -> None:
    """Append one plan chronicle event."""
    event = _chronicle_base_event(
        plan,
        source=source,
        entry_kind='plan',
        mode=str(plan.get('mode') or 'observe'),
    )
    event['recorded_at_utc'] = str(plan.get('generated_at_utc') or plan.get('generatedAtUtc') or _utc_now())
    event['generatedAtUtc'] = str(plan.get('generatedAtUtc') or '')
    event['inscription_refs'] = _plan_inscription_refs(plan)
    event['judgment'] = 'compiled'
    event['returned_to_deep'] = False
    event['escape_distance'] = SUCCESS_ESCAPE_DISTANCE
    event['notes'] = ''
    _append_jsonl_event(path, event)


def _append_run_chronicle(
    path: Path,
    *,
    stage: str,
    source: str,
    mode: str,
    judgment: str,
    reason: str,
    plan: Optional[Dict[str, object]] = None,
    inscription_refs: Optional[List[str]] = None,
    detail: str = '',
) -> None:
    """Append one universal-gate chronicle run event."""
    event = _chronicle_base_event(
        plan,
        source=source,
        entry_kind='run',
        mode=mode,
    )
    notes = _compose_notes(reason=reason, detail=detail)
    event.update(
        {
            'generatedAtUtc': _utc_now(),
            'status': str(judgment or '').strip(),
            'judgment': str(judgment or '').strip(),
            'reason': str(reason or '').strip(),
            'notes': notes,
            'inscription_refs': list(inscription_refs or []),
            'returned_to_deep': str(judgment or '').strip() != 'success',
            'escape_distance': (
                SUCCESS_ESCAPE_DISTANCE
                if str(judgment or '').strip() == 'success'
                else FAILURE_ESCAPE_DISTANCE
            ),
            'pathCount': _summary_value(plan, 'pathCount') if plan else 0,
            'claimCount': _summary_value(plan, 'claimCount') if plan else 0,
            'principleCount': _summary_value(plan, 'principleCount') if plan else 0,
            'proofSetCount': _summary_value(plan, 'proofSetCount') if plan else 0,
            'projectionCount': _summary_value(plan, 'projectionCount') if plan else 0,
            'constructionSetCount': _summary_value(plan, 'constructionSetCount') if plan else 0,
        }
    )
    event['stage'] = str(stage or '').strip()
    _append_jsonl_event(path, event)


def _compose_notes(*, reason: str, detail: str) -> str:
    """Render one compact chronicle notes field."""
    reason_token = str(reason or '').strip()
    detail_token = str(detail or '').strip()
    if reason_token and detail_token:
        return 'reason={0}; {1}'.format(reason_token, detail_token)
    if reason_token:
        return 'reason={0}'.format(reason_token)
    return detail_token


def _append_proof_chronicle(
    path: Path,
    *,
    stage: str,
    source: str,
    proof_set_id: str,
    command: str,
    judgment: str,
    return_code: int,
    plan: Optional[Dict[str, object]] = None,
) -> None:
    """Append one proof chronicle event."""
    event = _chronicle_base_event(
        plan,
        source=source,
        entry_kind='proof',
        mode='execute',
    )
    proof_ids = [str(proof_set_id or '').strip()] if str(proof_set_id or '').strip() else []
    notes = ''
    if str(judgment or '').strip() != 'success':
        notes = 'reason=proof_command_failed'
    event.update(
        {
            'generatedAtUtc': _utc_now(),
            'mode': 'execute',
            'stage': str(stage or '').strip(),
            'proofSetId': str(proof_set_id or '').strip(),
            'proofSetIds': proof_ids,
            'proof_set_ids': proof_ids,
            'measure_ids': list(proof_ids),
            'command': str(command or '').strip(),
            'inscription_refs': [str(command or '').strip()] if str(command or '').strip() else [],
            'status': str(judgment or '').strip(),
            'judgment': str(judgment or '').strip(),
            'reason': 'proof_command_failed' if str(judgment or '').strip() != 'success' else '',
            'notes': notes,
            'returnCode': int(return_code),
            'returned_to_deep': str(judgment or '').strip() != 'success',
            'escape_distance': (
                SUCCESS_ESCAPE_DISTANCE
                if str(judgment or '').strip() == 'success'
                else FAILURE_ESCAPE_DISTANCE
            ),
        }
    )
    _append_jsonl_event(path, event)


def _execute_proof_sets(
    plan: Dict[str, object],
    root: Path,
    telemetry_path: Path,
    *,
    source: str,
) -> Tuple[int, str]:
    """Execute proof-set commands in plan order and stop on first failure."""
    proof_sets = plan.get('proofSets')
    if not isinstance(proof_sets, list):
        return 0, ''
    stage = str(plan.get('stage') or '').strip()
    for proof_set in proof_sets:
        if not isinstance(proof_set, dict):
            continue
        proof_set_id = str(proof_set.get('id') or '').strip()
        commands = proof_set.get('commands')
        if not isinstance(commands, list):
            continue
        for command in commands:
            command_text = str(command or '').strip()
            if not command_text:
                continue
            emit_line(
                'Executing proof set {0}: {1}'.format(
                    proof_set_id or '<unknown>',
                    command_text,
                )
            )
            result = run_command(_split_command(command_text), cwd=root)
            return_code = int(getattr(result, 'returncode', 0) or 0)
            _append_proof_chronicle(
                telemetry_path,
                stage=stage,
                source=source,
                proof_set_id=proof_set_id,
                command=command_text,
                judgment='success' if return_code == 0 else 'failed',
                return_code=return_code,
                plan=plan,
            )
            if return_code != 0:
                detail = 'proof_set={0}; command={1}; return_code={2}'.format(
                    proof_set_id or '<unknown>',
                    command_text,
                    return_code,
                )
                return return_code or 1, detail
    return 0, ''


def _split_command(command: str) -> List[str]:
    """Split one proof command string into argv tokens."""
    return list(shlex.split(str(command), posix=False))


def _emit_summary(plan: dict, plan_json_path: Path, telemetry_path: Path, *, source: str) -> None:
    """Emit a concise observe-mode summary."""
    summary = plan.get('summary', {}) if isinstance(plan.get('summary'), dict) else {}
    mode = str(plan.get('mode') or 'observe').strip() or 'observe'
    emit_line('Universal gate {0} plan compiled.'.format(mode))
    emit_line('Source: {0}'.format(source))
    emit_line('Stage: {0}'.format(plan.get('stage')))
    emit_line('Paths: {0}'.format(summary.get('pathCount', 0)))
    emit_line('Claims: {0}'.format(_join_ids(plan.get('claims', []))))
    emit_line('Principles: {0}'.format(_join_ids(plan.get('principles', []))))
    emit_line('Proof sets: {0}'.format(_join_ids(plan.get('proofSets', []))))
    emit_line('Projections: {0}'.format(_join_ids(plan.get('projections', []))))
    emit_line('Construction sets: {0}'.format(_join_ids(plan.get('constructionSets', []))))
    emit_line('Plan JSON: {0}'.format(plan_json_path.as_posix()))
    emit_line('Chronicle JSONL: {0}'.format(telemetry_path.as_posix()))


def _summary_value(plan: dict, key: str) -> int:
    """Return one integer summary value from plan payload."""
    summary = plan.get('summary', {}) if isinstance(plan.get('summary'), dict) else {}
    try:
        return int(summary.get(key, 0))
    except (TypeError, ValueError):
        return 0


def _resolve_source(value: object) -> str:
    """Normalize one caller source token for telemetry."""
    token = str(value or '').strip().replace(' ', '_')
    return token or 'manual_cli'


def _resolve_telemetry_output_override(args: SimpleNamespace) -> Optional[str]:
    """Return the explicit telemetry output override from modern or legacy args."""
    telemetry_jsonl = getattr(args, 'telemetry_jsonl', None)
    if telemetry_jsonl:
        return str(telemetry_jsonl)
    chronicle_jsonl = getattr(args, 'chronicle_jsonl', None)
    if chronicle_jsonl:
        return str(chronicle_jsonl)
    return None


def _utc_now() -> str:
    """Return current UTC timestamp in canonical ISO-8601 form."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _join_ids(items: object) -> str:
    """Render comma-separated ids from a list of payload objects."""
    if not isinstance(items, list) or not items:
        return 'none'
    values = []
    for item in items:
        if not isinstance(item, dict):
            continue
        token = str(item.get('id') or '').strip()
        if token:
            values.append(token)
    return ', '.join(values) if values else 'none'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
