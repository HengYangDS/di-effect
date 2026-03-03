"""Run a single-agent, role-based autonomy cycle with structured artifacts."""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3
import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_PROFILES = {'daily', 'weekly', 'full'}
VALID_VERIFY_MODES = {'fast', 'full'}
VALID_PHASES = {'full', 'scout', 'architect', 'executor', 'verifier', 'governor', 'curator'}
ROLE_SEQUENCE = ('scout', 'architect', 'executor', 'verifier', 'governor', 'curator')
MAX_OUTPUT_CHARS = 4000

_DEFAULTS = SimpleNamespace(
    profile='daily',
    phase='full',
    verify_mode='fast',
    artifact_root='var/artifacts/autonomy',
    decision_specs_path='var/artifacts/autonomy/decision_specs.json',
    verify_report_path='var/artifacts/autonomy/verify_report.json',
    cycle_report_path='var/artifacts/autonomy/latest_cycle.json',
    events_log_path='var/artifacts/autonomy/events.jsonl',
    memory_db_path='var/tools/autonomy/memory/autonomy_memory.sqlite',
    memory_log_path='var/artifacts/autonomy/memory_log.jsonl',
    max_decisions=20,
    max_changed_files=60,
    continue_on_failure=True,
    commit=False,
    commit_message='chore(autonomous): single-agent cycle',
    commit_retries=2,
    commit_no_verify_fallback=True,
    dry_run=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run a single-agent role pipeline.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Autonomy profile: daily, weekly, or full.',
    ),
    phase: str = typer.Option(
        _DEFAULTS.phase,
        '--phase',
        help='Execution phase: full|scout|architect|executor|verifier|governor|curator.',
    ),
    verify_mode: str = typer.Option(
        _DEFAULTS.verify_mode,
        '--verify-mode',
        help='Verification mode: fast|full.',
    ),
    artifact_root: str = typer.Option(
        _DEFAULTS.artifact_root,
        '--artifact-root',
        help='Artifact root directory for autonomy outputs.',
    ),
    decision_specs_path: str = typer.Option(
        _DEFAULTS.decision_specs_path,
        '--decision-specs-path',
        help='Decision spec JSON output path.',
    ),
    verify_report_path: str = typer.Option(
        _DEFAULTS.verify_report_path,
        '--verify-report-path',
        help='Verification report JSON output path.',
    ),
    cycle_report_path: str = typer.Option(
        _DEFAULTS.cycle_report_path,
        '--cycle-report-path',
        help='Cycle report JSON output path.',
    ),
    events_log_path: str = typer.Option(
        _DEFAULTS.events_log_path,
        '--events-log-path',
        help='Cycle event JSONL output path.',
    ),
    memory_db_path: str = typer.Option(
        _DEFAULTS.memory_db_path,
        '--memory-db-path',
        help='SQLite memory database path.',
    ),
    memory_log_path: str = typer.Option(
        _DEFAULTS.memory_log_path,
        '--memory-log-path',
        help='Memory JSONL output path.',
    ),
    max_decisions: int = typer.Option(
        _DEFAULTS.max_decisions,
        '--max-decisions',
        min=1,
        help='Maximum decision specs generated during architect phase.',
    ),
    max_changed_files: int = typer.Option(
        _DEFAULTS.max_changed_files,
        '--max-changed-files',
        min=1,
        help='Governor hard limit for changed files after cycle.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--stop-on-failure',
        help='Continue remaining phases when one role fails.',
    ),
    commit: bool = typer.Option(
        _DEFAULTS.commit,
        '--commit',
        help='Forward commit option to autonomous evolve executor phase.',
    ),
    commit_message: str = typer.Option(
        _DEFAULTS.commit_message,
        '--commit-message',
        help='Commit message for executor when --commit is set.',
    ),
    commit_retries: int = typer.Option(
        _DEFAULTS.commit_retries,
        '--commit-retries',
        min=0,
        help='Commit retry count forwarded to autonomous evolve.',
    ),
    commit_no_verify_fallback: bool = typer.Option(
        _DEFAULTS.commit_no_verify_fallback,
        '--commit-no-verify-fallback/--no-commit-no-verify-fallback',
        help='Forward no-verify fallback behavior to autonomous evolve.',
    ),
    dry_run: bool = typer.Option(
        _DEFAULTS.dry_run,
        '--dry-run',
        help='Print commands without executing external commands.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run a role-based autonomy cycle."""
    args = SimpleNamespace(
        profile=profile,
        phase=phase,
        verify_mode=verify_mode,
        artifact_root=artifact_root,
        decision_specs_path=decision_specs_path,
        verify_report_path=verify_report_path,
        cycle_report_path=cycle_report_path,
        events_log_path=events_log_path,
        memory_db_path=memory_db_path,
        memory_log_path=memory_log_path,
        max_decisions=max_decisions,
        max_changed_files=max_changed_files,
        continue_on_failure=continue_on_failure,
        commit=commit,
        commit_message=commit_message,
        commit_retries=commit_retries,
        commit_no_verify_fallback=commit_no_verify_fallback,
        dry_run=dry_run,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _validate_args(args)
    return _run_cycle(args)


# ============================================================================
# Helpers
# ============================================================================


def _validate_args(args: SimpleNamespace) -> None:
    """Validate CLI arguments."""
    profile = str(args.profile).strip().lower()
    if profile not in VALID_PROFILES:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    phase = str(args.phase).strip().lower()
    if phase not in VALID_PHASES:
        raise typer.BadParameter(
            'phase must be one of full, scout, architect, executor, verifier, governor, curator.'
        )
    verify_mode = str(args.verify_mode).strip().lower()
    if verify_mode not in VALID_VERIFY_MODES:
        raise typer.BadParameter('verify-mode must be fast or full.')


def _run_cycle(args: SimpleNamespace) -> int:
    """Run the role sequence and emit structured outputs."""
    root = repo_root()
    start_ts = _utc_now()
    cycle_id = 'single_agent_{0}'.format(_utc_compact())
    baseline_changed = _git_status_paths(root)
    selected_roles = _resolve_roles(str(args.phase).strip().lower())
    artifact_root = _resolve_path(root, args.artifact_root)
    artifact_root.mkdir(parents=True, exist_ok=True)
    decision_specs_path = _resolve_path(root, args.decision_specs_path)
    verify_report_path = _resolve_path(root, args.verify_report_path)
    cycle_report_path = _resolve_path(root, args.cycle_report_path)
    events_log_path = _resolve_path(root, args.events_log_path)
    memory_db_path = _resolve_path(root, args.memory_db_path)
    memory_log_path = _resolve_path(root, args.memory_log_path)

    context = {
        'root': root,
        'profile': str(args.profile).strip().lower(),
        'verify_mode': str(args.verify_mode).strip().lower(),
        'artifact_root': artifact_root,
        'decision_specs_path': decision_specs_path,
        'verify_report_path': verify_report_path,
        'memory_db_path': memory_db_path,
        'memory_log_path': memory_log_path,
        'max_decisions': int(args.max_decisions),
        'max_changed_files': int(args.max_changed_files),
        'continue_on_failure': bool(args.continue_on_failure),
        'commit': bool(args.commit),
        'commit_message': str(args.commit_message),
        'commit_retries': int(args.commit_retries),
        'commit_no_verify_fallback': bool(args.commit_no_verify_fallback),
        'dry_run': bool(args.dry_run),
        'baseline_changed': baseline_changed,
        'verifier_exit_code': 0,
        'verifier_status': 'not_run',
    }
    role_records: List[Dict[str, object]] = []
    exit_code = 0
    for role in selected_roles:
        started = time.time()
        handler = _ROLE_HANDLERS[role]
        record = handler(context)
        duration = round(time.time() - started, 3)
        record['duration_seconds'] = duration
        role_records.append(record)
        emit_line(
            'Role {0}: status={1} exit_code={2} duration={3}s'.format(
                role,
                record.get('status', 'unknown'),
                int(record.get('exit_code', 0)),
                duration,
            )
        )
        if int(record.get('exit_code', 0)) == 0:
            continue
        if exit_code == 0:
            exit_code = int(record.get('exit_code', 0))
        if not bool(args.continue_on_failure):
            break

    final_changed = _git_status_paths(root)
    report = {
        'cycle_id': cycle_id,
        'started_at': start_ts,
        'finished_at': _utc_now(),
        'profile': context['profile'],
        'phase': str(args.phase).strip().lower(),
        'verify_mode': context['verify_mode'],
        'roles': role_records,
        'baseline_changed_files': baseline_changed,
        'final_changed_files': final_changed,
        'summary': {
            'selected_roles': selected_roles,
            'failed_roles': len(
                [item for item in role_records if int(item.get('exit_code', 0)) != 0]
            ),
            'status': 'ok' if exit_code == 0 else 'failed',
            'exit_code': exit_code,
        },
    }
    _write_json(cycle_report_path, report)
    _append_jsonl(events_log_path, report)
    _record_memory_summary(
        memory_db_path=memory_db_path, memory_log_path=memory_log_path, report=report
    )
    emit_line('Single-agent cycle report: {0}'.format(cycle_report_path))
    return exit_code


def _resolve_roles(phase: str) -> List[str]:
    """Resolve execution role list from phase selector."""
    if phase == 'full':
        return list(ROLE_SEQUENCE)
    return [phase]


def _role_scout(context: Dict[str, object]) -> Dict[str, object]:
    """Discover opportunities and write scout artifact references."""
    root = context['root']
    commands = [
        [sys.executable, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
        [sys.executable, '-m', 'scripts.maintenance.discover_skill_opportunities'],
    ]
    results = _run_commands(commands=commands, root=root, dry_run=bool(context['dry_run']))
    exit_code = _first_failure(results)
    return {
        'role': 'scout',
        'status': 'ok' if exit_code == 0 else 'failed',
        'exit_code': exit_code,
        'commands': results,
        'artifacts': {
            'refactor_opportunities': 'var/artifacts/refactor/opportunities.json',
            'skill_opportunities': 'var/artifacts/skills/opportunities.json',
        },
    }


def _role_architect(context: Dict[str, object]) -> Dict[str, object]:
    """Create decision specs from discovered opportunities."""
    root = context['root']
    max_decisions = int(context['max_decisions'])
    decision_specs_path = context['decision_specs_path']
    specs, source_counts = _build_decision_specs(root=root, max_decisions=max_decisions)
    _write_json(
        decision_specs_path, {'generated_at': _utc_now(), 'items': specs, 'sources': source_counts}
    )
    return {
        'role': 'architect',
        'status': 'ok',
        'exit_code': 0,
        'decision_count': len(specs),
        'sources': source_counts,
        'artifact': str(decision_specs_path),
    }


def _role_executor(context: Dict[str, object]) -> Dict[str, object]:
    """Run autonomous evolve as the execution role."""
    root = context['root']
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.autonomous_evolve',
        '--profile',
        str(context['profile']),
        '--continue-on-failure',
    ]
    if bool(context['commit']):
        command.extend(
            [
                '--commit',
                '--commit-message',
                str(context['commit_message']),
                '--commit-retries',
                str(int(context['commit_retries'])),
            ]
        )
        if bool(context['commit_no_verify_fallback']):
            command.append('--commit-no-verify-fallback')
        else:
            command.append('--no-commit-no-verify-fallback')
    result = _run_commands(commands=[command], root=root, dry_run=bool(context['dry_run']))[0]
    return {
        'role': 'executor',
        'status': 'ok' if int(result['exit_code']) == 0 else 'failed',
        'exit_code': int(result['exit_code']),
        'command': result,
    }


def _role_verifier(context: Dict[str, object]) -> Dict[str, object]:
    """Run cross-platform CI verification gate and persist a verifier report."""
    root = context['root']
    verify_report_path = context['verify_report_path']
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_ci_pipeline',
        '--mode',
        str(context['verify_mode']),
        '--auto-discover-refactor-opportunities',
        '--auto-sync-refactor-tasks',
    ]
    result = _run_commands(commands=[command], root=root, dry_run=bool(context['dry_run']))[0]
    payload = {
        'generated_at': _utc_now(),
        'mode': str(context['verify_mode']),
        'exit_code': int(result['exit_code']),
        'status': 'ok' if int(result['exit_code']) == 0 else 'failed',
        'command': result,
    }
    _write_json(verify_report_path, payload)
    context['verifier_exit_code'] = int(result['exit_code'])
    context['verifier_status'] = payload['status']
    return {
        'role': 'verifier',
        'status': payload['status'],
        'exit_code': int(result['exit_code']),
        'artifact': str(verify_report_path),
    }


def _role_governor(context: Dict[str, object]) -> Dict[str, object]:
    """Evaluate run risk budget and emit rollback artifact."""
    root = context['root']
    baseline_changed = list(context['baseline_changed'])
    after_changed = _git_status_paths(root)
    added = sorted(set(after_changed).difference(set(baseline_changed)))
    changed_count = len(after_changed)
    max_changed = int(context['max_changed_files'])
    rollback_patch = Path(context['artifact_root']) / 'rollback.patch'
    patch_result = run_command(
        ['git', 'diff', '--binary'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    patch_text = patch_result.stdout or ''
    if patch_text:
        rollback_patch.parent.mkdir(parents=True, exist_ok=True)
        rollback_patch.write_text(patch_text, encoding='utf-8')
    status = 'ok'
    exit_code = 0
    reasons: List[str] = []
    if int(context['verifier_exit_code']) != 0:
        status = 'failed'
        exit_code = int(context['verifier_exit_code'])
        reasons.append('verifier_failed')
    if changed_count > max_changed:
        status = 'failed'
        if exit_code == 0:
            exit_code = 3
        reasons.append('changed_file_budget_exceeded')
    return {
        'role': 'governor',
        'status': status,
        'exit_code': exit_code,
        'reasons': reasons,
        'changed_files': changed_count,
        'max_changed_files': max_changed,
        'new_changed_files': added,
        'rollback_patch': str(rollback_patch),
    }


def _role_curator(context: Dict[str, object]) -> Dict[str, object]:
    """Run learning/tuning sync tasks and persist compact memory artifacts."""
    root = context['root']
    commands = [
        [
            sys.executable,
            '-m',
            'scripts.maintenance.tune_skill_opportunity_weights',
            '--profile',
            'unattended',
        ],
        [sys.executable, '-m', 'scripts.maintenance.sync_skill_evolution_tasks', '--apply'],
    ]
    results = _run_commands(commands=commands, root=root, dry_run=bool(context['dry_run']))
    exit_code = _first_failure(results)
    return {
        'role': 'curator',
        'status': 'ok' if exit_code == 0 else 'failed',
        'exit_code': exit_code,
        'commands': results,
    }


_ROLE_HANDLERS = {
    'scout': _role_scout,
    'architect': _role_architect,
    'executor': _role_executor,
    'verifier': _role_verifier,
    'governor': _role_governor,
    'curator': _role_curator,
}


def _build_decision_specs(
    *, root: Path, max_decisions: int
) -> Tuple[List[Dict[str, object]], Dict[str, int]]:
    """Build a unified decision-spec backlog from refactor + skill opportunities."""
    specs: List[Dict[str, object]] = []
    source_counts = {'refactor': 0, 'skills': 0}
    refactor = _load_json(root / 'var/artifacts/refactor/opportunities.json')
    skill = _load_json(root / 'var/artifacts/skills/opportunities.json')
    ref_rows = refactor.get('opportunities')
    if isinstance(ref_rows, list):
        for item in ref_rows:
            if not isinstance(item, dict):
                continue
            specs.append(
                {
                    'id': str(item.get('id') or ''),
                    'source': 'refactor',
                    'score': int(item.get('score') or 0),
                    'domain': str(item.get('domain') or ''),
                    'goal': str(item.get('goal') or ''),
                    'action': str(item.get('action') or ''),
                    'risk_budget': str(item.get('risk_budget') or ''),
                    'confidence': str(item.get('confidence') or 'low'),
                    'files': list(item.get('files') or []),
                    'acceptance': list(item.get('acceptance') or []),
                }
            )
            source_counts['refactor'] += 1
    skill_rows = skill.get('opportunities')
    if isinstance(skill_rows, list):
        for item in skill_rows:
            if not isinstance(item, dict):
                continue
            specs.append(
                {
                    'id': str(item.get('id') or ''),
                    'source': 'skills',
                    'score': int(item.get('score') or 0),
                    'domain': str(item.get('domain') or ''),
                    'goal': str(item.get('goal') or ''),
                    'action': str(item.get('action') or 'update-skill'),
                    'risk_budget': str(item.get('risk_budget') or 'low'),
                    'confidence': str(item.get('confidence') or 'medium'),
                    'files': list(item.get('files') or []),
                    'acceptance': list(item.get('acceptance') or []),
                }
            )
            source_counts['skills'] += 1
    specs.sort(key=lambda row: (-int(row.get('score') or 0), str(row.get('id') or '')))
    return specs[:max_decisions], source_counts


def _run_commands(
    *, root: Path, commands: Sequence[Sequence[str]], dry_run: bool
) -> List[Dict[str, object]]:
    """Run command sequence and collect compact execution rows."""
    rows: List[Dict[str, object]] = []
    for command in commands:
        command_list = list(command)
        if dry_run:
            rows.append(
                {
                    'command': command_list,
                    'exit_code': 0,
                    'stdout': '',
                    'stderr': '',
                    'dry_run': True,
                }
            )
            continue
        result = run_command(command_list, cwd=root, check=False, capture_output=True)
        rows.append(
            {
                'command': command_list,
                'exit_code': int(result.returncode),
                'stdout': _truncate_text(result.stdout or ''),
                'stderr': _truncate_text(result.stderr or ''),
                'dry_run': False,
            }
        )
    return rows


def _first_failure(rows: Sequence[Dict[str, object]]) -> int:
    """Return first non-zero exit code or zero."""
    for row in rows:
        code = int(row.get('exit_code', 0))
        if code != 0:
            return code
    return 0


def _git_status_paths(root: Path) -> List[str]:
    """Return normalized changed paths from git status --porcelain."""
    result = run_command(
        ['git', 'status', '--porcelain'], cwd=root, check=False, capture_output=True
    )
    if result.returncode != 0:
        return []
    paths: List[str] = []
    for line in (result.stdout or '').splitlines():
        raw = line[3:].strip() if len(line) >= 3 else line.strip()
        if not raw:
            continue
        if ' -> ' in raw:
            _, _, rhs = raw.partition(' -> ')
            raw = rhs.strip()
        paths.append(raw.replace('\\', '/'))
    return sorted(set(paths))


def _record_memory_summary(
    *,
    memory_db_path: Path,
    memory_log_path: Path,
    report: Dict[str, object],
) -> None:
    """Persist compact cycle memory into SQLite + JSONL."""
    memory_db_path.parent.mkdir(parents=True, exist_ok=True)
    memory_log_path.parent.mkdir(parents=True, exist_ok=True)
    payload_text = json.dumps(report, ensure_ascii=True)
    with sqlite3.connect(memory_db_path) as conn:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS autonomy_memory ('
            'id INTEGER PRIMARY KEY AUTOINCREMENT, '
            'ts TEXT NOT NULL, '
            'cycle_id TEXT NOT NULL, '
            'status TEXT NOT NULL, '
            'payload_json TEXT NOT NULL'
            ')'
        )
        conn.execute(
            'INSERT INTO autonomy_memory (ts, cycle_id, status, payload_json) VALUES (?, ?, ?, ?)',
            (
                _utc_now(),
                str(report.get('cycle_id') or ''),
                str(report.get('summary', {}).get('status') or 'unknown'),
                payload_text,
            ),
        )
        conn.commit()
    _append_jsonl(memory_log_path, report)


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload with stable formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    """Append one JSONL row."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, ensure_ascii=True) + '\n'
    with path.open('a', encoding='utf-8') as handle:
        handle.write(line)


def _load_json(path: Path) -> Dict[str, object]:
    """Load a JSON file with safe fallback."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _truncate_text(value: str) -> str:
    """Truncate command output for compact report storage."""
    if len(value) <= MAX_OUTPUT_CHARS:
        return value
    return value[:MAX_OUTPUT_CHARS] + '\n...[truncated]...'


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve repo-relative or absolute path."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_compact() -> str:
    """Return compact UTC timestamp for IDs."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
