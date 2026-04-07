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
    try:
        paths = _resolve_paths(args, root)
        if paths is None:
            _append_run_telemetry(
                telemetry_path,
                stage=args.stage,
                source=source,
                mode='observe',
                status='failed',
                reason='changed_path_resolution_failed',
                path_count=0,
            )
            emit_line('Unable to resolve changed paths from git diff.')
            return 1
        plan = compile_governance_plan(profile, paths, stage=args.stage)
        mode = 'execute' if bool(getattr(args, 'execute', False)) else 'observe'
        plan['mode'] = mode
        _write_plan(plan_json_path, plan)
        _append_telemetry(telemetry_path, plan, source=source)
        if mode == 'execute':
            code, detail = _execute_proof_sets(plan, root, telemetry_path, source=source)
            _append_run_telemetry(
                telemetry_path,
                stage=str(plan.get('stage') or args.stage),
                source=source,
                mode=mode,
                status='success' if code == 0 else 'failed',
                reason='' if code == 0 else 'proof_command_failed',
                path_count=_summary_value(plan, 'pathCount'),
                claim_count=_summary_value(plan, 'claimCount'),
                principle_count=_summary_value(plan, 'principleCount'),
                proof_set_count=_summary_value(plan, 'proofSetCount'),
                projection_count=_summary_value(plan, 'projectionCount'),
                construction_set_count=_summary_value(plan, 'constructionSetCount'),
                detail=detail,
            )
            _emit_summary(plan, plan_json_path, telemetry_path, source=source)
            if code != 0:
                emit_line('Universal gate proof execution failed: {0}'.format(detail))
            return code
        _append_run_telemetry(
            telemetry_path,
            stage=str(plan.get('stage') or args.stage),
            source=source,
            mode=mode,
            status='success',
            reason='',
            path_count=_summary_value(plan, 'pathCount'),
            claim_count=_summary_value(plan, 'claimCount'),
            principle_count=_summary_value(plan, 'principleCount'),
            proof_set_count=_summary_value(plan, 'proofSetCount'),
            projection_count=_summary_value(plan, 'projectionCount'),
            construction_set_count=_summary_value(plan, 'constructionSetCount'),
        )
        _emit_summary(plan, plan_json_path, telemetry_path, source=source)
        return 0
    except Exception as exc:  # noqa: BLE001 - CLI should emit stable failure telemetry
        _append_run_telemetry(
            telemetry_path,
            stage=str(getattr(args, 'stage', '') or ''),
            source=source,
            mode='execute' if bool(getattr(args, 'execute', False)) else 'observe',
            status='failed',
            reason='unexpected_error',
            path_count=0,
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


def _append_telemetry(path: Path, plan: dict, *, source: str) -> None:
    """Append one plan event to telemetry JSONL."""
    event = {
        'type': 'universal_gate.plan',
        'generatedAtUtc': plan.get('generatedAtUtc'),
        'mode': plan.get('mode'),
        'stage': plan.get('stage'),
        'source': source,
        'paths': plan.get('paths', []),
        'claimIds': [item.get('id') for item in plan.get('claims', [])],
        'principleIds': [item.get('id') for item in plan.get('principles', [])],
        'proofSetIds': [item.get('id') for item in plan.get('proofSets', [])],
        'projectionIds': [item.get('id') for item in plan.get('projections', [])],
        'constructionSetIds': [item.get('id') for item in plan.get('constructionSets', [])],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(event, sort_keys=True) + '\n')


def _append_run_telemetry(
    path: Path,
    *,
    stage: str,
    source: str,
    mode: str,
    status: str,
    reason: str,
    path_count: int,
    claim_count: int = 0,
    principle_count: int = 0,
    proof_set_count: int = 0,
    projection_count: int = 0,
    construction_set_count: int = 0,
    detail: str = '',
) -> None:
    """Append one universal-gate run event to telemetry JSONL."""
    event = {
        'type': 'universal_gate.run',
        'generatedAtUtc': _utc_now(),
        'mode': str(mode or '').strip() or 'observe',
        'stage': str(stage or '').strip(),
        'source': source,
        'status': str(status or '').strip(),
        'reason': str(reason or '').strip(),
        'pathCount': int(path_count),
        'claimCount': int(claim_count),
        'principleCount': int(principle_count),
        'proofSetCount': int(proof_set_count),
        'projectionCount': int(projection_count),
        'constructionSetCount': int(construction_set_count),
        'detail': str(detail or '').strip(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(event, sort_keys=True) + '\n')


def _append_proof_telemetry(
    path: Path,
    *,
    stage: str,
    source: str,
    proof_set_id: str,
    command: str,
    status: str,
    return_code: int,
) -> None:
    """Append one universal-gate proof-command event to telemetry JSONL."""
    event = {
        'type': 'universal_gate.proof',
        'generatedAtUtc': _utc_now(),
        'mode': 'execute',
        'stage': str(stage or '').strip(),
        'source': source,
        'proofSetId': str(proof_set_id or '').strip(),
        'command': str(command or '').strip(),
        'status': str(status or '').strip(),
        'returnCode': int(return_code),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(event, sort_keys=True) + '\n')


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
            _append_proof_telemetry(
                telemetry_path,
                stage=stage,
                source=source,
                proof_set_id=proof_set_id,
                command=command_text,
                status='success' if return_code == 0 else 'failed',
                return_code=return_code,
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
    emit_line('Telemetry JSONL: {0}'.format(telemetry_path.as_posix()))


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
