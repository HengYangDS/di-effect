"""Run data platform example scripts with the repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import record_assumption
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import load_env_file
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._script_utils import resolve_env_file
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run di-effect data platform examples.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _env_bool(env: dict, name: str, default: bool = False) -> bool:
    """Internal helper for env bool."""
    value = env.get(name)
    if value is None or value == '':
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _bootstrap_sys_path(root: Path) -> None:
    """Internal helper for bootstrap sys path."""
    for src_path in package_src_paths(root):
        src_str = str(src_path)
        if src_str not in sys.path:
            sys.path.insert(0, src_str)


def _utc_now() -> str:
    """Internal helper for utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _should_wait_for_dolphindb(env: dict) -> bool:
    """Return whether wait for dolphindb."""
    if not env.get('DI_EFFECT_IT_DOLPHINDB_URL'):
        return False
    if not _env_bool(env, 'DI_EFFECT_E2E_USE_DOLPHINDB', default=False):
        return False
    return not _env_bool(env, 'DI_EFFECT_E2E_SKIP_DOLPHINDB_WAIT', default=False)


def _wait_settings(env: dict) -> tuple:
    """Internal helper for wait settings."""
    retries_raw = env.get('DI_EFFECT_E2E_DOLPHINDB_RETRIES', '30')
    sleep_raw = env.get('DI_EFFECT_E2E_DOLPHINDB_SLEEP', '2')
    try:
        retries = int(retries_raw)
    except ValueError:
        retries = 30
    try:
        sleep_s = float(sleep_raw)
    except ValueError:
        sleep_s = 2.0
    return retries, sleep_s


def _probe_dolphindb(url: str, user: Optional[str], password: Optional[str]) -> None:
    """Internal helper for probe dolphindb."""
    from di_effect_db.dolphindb.client import create_dolphindb_session

    session = create_dolphindb_session(url, user=user, password=password)
    try:
        runner = getattr(session, 'run', None) or getattr(session, 'execute', None)
        if callable(runner):
            runner('1+1')
    finally:
        closer = getattr(session, 'close', None)
        if callable(closer):
            closer()


def _wait_for_dolphindb(env: dict) -> None:
    """Internal helper for wait for dolphindb."""
    if not _should_wait_for_dolphindb(env):
        return
    url = env.get('DI_EFFECT_IT_DOLPHINDB_URL')
    if not url:
        return
    retries, sleep_s = _wait_settings(env)
    user = env.get('DI_EFFECT_IT_DOLPHINDB_USER')
    password = env.get('DI_EFFECT_IT_DOLPHINDB_PASSWORD')
    last_error = None
    for attempt in range(1, max(retries, 1) + 1):
        try:
            _probe_dolphindb(url, user, password)
            if attempt > 1:
                print(f'DolphinDB ready after {attempt} attempts.')
            return
        except ImportError:
            print('DolphinDB client unavailable; skipping readiness wait.')
            return
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
            last_error = exc
            time.sleep(sleep_s)

    raise RuntimeError(f'DolphinDB not ready after {retries} attempts. Last error: {last_error}')


_DEFAULTS = SimpleNamespace(
    include_e2e=False,
    verbose_output=False,
    env_file=None,
    evidence_dir=None,
    evidence_tag=None,
)


def _prepare_e2e_env(
    root: Path, args: SimpleNamespace, env: dict, evidence: EvidenceSession
) -> None:
    """Prepare e2e env."""
    env_file = resolve_env_file(root, args.env_file)
    if env_file:
        env.update(load_env_file(env_file))
    else:
        record_assumption(
            evidence.evidence_dir,
            context='e2e env file not found',
            decision='use environment variables only',
            alternatives=['pass --env-file explicitly'],
            reason='continue e2e run without blocking on env file discovery',
            revisit=True,
        )
    if env.get('DI_EFFECT_IT_DOLPHINDB_URL') and not env.get('DI_EFFECT_E2E_USE_DOLPHINDB'):
        env['DI_EFFECT_E2E_USE_DOLPHINDB'] = '1'
    _wait_for_dolphindb(env)


def _emit_verbose_output(args: SimpleNamespace, env: dict, evidence: EvidenceSession) -> None:
    """Emit verbose output."""
    evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if args.include_e2e:
        evidence.emit(
            'E2E env loaded from .env.integration.local/.example (override via --env-file).'
        )
    if evidence.evidence_dir:
        evidence.emit(f'Evidence log dir: {evidence.evidence_dir}')


def _example_paths(root: Path, include_e2e: bool) -> list:
    """Internal helper for example paths."""
    examples = [
        root / 'examples' / 'data_platform' / 'ingestion' / 'db_object_store_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'object_store_ingestion_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'redis_snapshot_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'rdbms_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'memmap_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'dolphindb_to_memmap_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_fundamental_pit_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_minute_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_tick_snapshot_poc.py',
        root / 'examples' / 'data_platform' / 'cdc' / 'cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'cdc' / 'binlog_cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_sink_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_source_fusion_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_source_pit_poc.py',
        root / 'examples' / 'data_platform' / 'governance' / 'datahub_emit_poc.py',
        root / 'examples' / 'data_platform' / 'governance' / 'data_map_quality_lineage_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage1_monitoring_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage2_governance_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage3_streaming_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage4_compliance_cost_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage5_feature_store_poc.py',
    ]
    if include_e2e:
        examples.append(root / 'examples' / 'data_platform' / 'e2e' / 'quant_daily_e2e.py')
    return examples


def _write_run_header(args: SimpleNamespace, evidence: EvidenceSession) -> None:
    """Internal helper for write run header."""
    if not evidence.log_handle:
        return
    evidence.write(f'include_e2e={args.include_e2e}')
    if args.env_file:
        evidence.write(f'env_file={args.env_file}')


def _run_examples(
    examples: list,
    root: Path,
    env: dict,
    evidence: EvidenceSession,
    summary_entries: list,
) -> int:
    """Internal helper for run examples."""
    for path in examples:
        if not path.exists():
            raise FileNotFoundError(f'Example not found: {path}')
        evidence.emit(f'Running {path}')
        started_at = _utc_now()
        exit_code = evidence.run_command([sys.executable, str(path)], env=env, cwd=root)
        finished_at = _utc_now()
        if evidence.log_handle:
            evidence.write(f'run={path} start={started_at} end={finished_at} code={exit_code}')
        summary_entries.append(
            {
                'path': str(path),
                'started_at': started_at,
                'finished_at': finished_at,
                'exit_code': exit_code,
            }
        )
        if exit_code != 0:
            return exit_code
    return 0


def _write_summary(
    evidence: EvidenceSession,
    args: SimpleNamespace,
    summary_entries: list,
) -> Optional[Path]:
    """Internal helper for write summary."""
    if not evidence.evidence_dir:
        return None
    summary_path = evidence.evidence_dir / 'data-platform-examples.json'
    summary = {
        'started_at': summary_entries[0]['started_at'] if summary_entries else _utc_now(),
        'finished_at': _utc_now(),
        'include_e2e': args.include_e2e,
        'env_file': args.env_file,
        'runs': summary_entries,
    }
    with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(summary, indent=2) + '\n')
    return summary_path


def _finalize_evidence(
    evidence: EvidenceSession,
    args: SimpleNamespace,
    summary_entries: list,
    summary_path: Optional[Path],
    completed_ok: bool,
) -> None:
    """Internal helper for finalize evidence."""
    status = 'success' if not summary_entries or summary_entries[-1]['exit_code'] == 0 else 'failed'
    exit_code = summary_entries[-1]['exit_code'] if summary_entries else 0
    if completed_ok:
        evidence.emit('Data platform examples completed successfully.')
    evidence.record_latest(
        'data_platform_examples',
        extra={
            'status': status,
            'exit_code': exit_code,
            'include_e2e': args.include_e2e,
            'summary': str(summary_path) if summary_path else None,
        },
    )
    evidence.close(status=status, exit_code=exit_code)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    include_e2e: bool = typer.Option(
        _DEFAULTS.include_e2e,
        '--include-e2e',
        help='Include e2e examples.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file to load for examples.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        include_e2e=include_e2e,
        verbose_output=verbose_output,
        env_file=env_file,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    _bootstrap_sys_path(root)
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='data-platform-examples.log',
        metadata={'tool': 'run_data_platform_examples', 'include_e2e': args.include_e2e},
    )
    summary_entries = []

    if args.include_e2e:
        _prepare_e2e_env(root, args, env, evidence)

    if args.verbose_output:
        _emit_verbose_output(args, env, evidence)

    examples = _example_paths(root, args.include_e2e)

    completed_ok = False
    try:
        _write_run_header(args, evidence)
        exit_code = _run_examples(examples, root, env, evidence, summary_entries)
        completed_ok = exit_code == 0
        if exit_code != 0:
            return exit_code
    finally:
        summary_path = _write_summary(evidence, args, summary_entries)
        _finalize_evidence(evidence, args, summary_entries, summary_path, completed_ok)

    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
