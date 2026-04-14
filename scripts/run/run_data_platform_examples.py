"""Run data platform example scripts with the repo PYTHONPATH."""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.config.env import EnvReader
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import INTEGRATION_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_env_file_layers
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect data platform examples.', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    include_e2e=False,
    verbose_output=False,
    env_file=None,
    evidence_dir=None,
    evidence_tag=None,
)


@app.command()
def run(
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
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        include_e2e=include_e2e,
        verbose_output=verbose_output,
        env_file=env_file,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute the data-platform examples workflow."""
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
    resolved_e2e_env_file = None

    if args.include_e2e:
        resolved_e2e_env_file = _prepare_e2e_env(root, args, env, evidence)

    if args.verbose_output:
        _emit_verbose_output(args, env, evidence, resolved_e2e_env_file)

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


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_sys_path(root: Path) -> None:
    """Bootstrap sys path."""
    apply_sys_path(root, include_root=False)


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _should_wait_for_dolphindb(env: dict) -> bool:
    """Return whether wait for dolphindb."""
    reader = EnvReader(env)
    if not reader.get('DI_EFFECT_IT_DOLPHINDB_URL'):
        return False
    if not reader.get_bool('DI_EFFECT_E2E_USE_DOLPHINDB', default=False):
        return False
    return not reader.get_bool('DI_EFFECT_E2E_SKIP_DOLPHINDB_WAIT', default=False)


def _wait_settings(env: dict) -> tuple:
    """Return wait settings."""
    reader = EnvReader(env)
    retries_raw = reader.get('DI_EFFECT_E2E_DOLPHINDB_RETRIES', default='30')
    sleep_raw = reader.get('DI_EFFECT_E2E_DOLPHINDB_SLEEP', default='2')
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
    """Return probe dolphindb."""
    from di_effect_adapters.db.dolphindb.client import create_dolphindb_session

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
    """Return wait for dolphindb."""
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
                emit_line(f'DolphinDB ready after {attempt} attempts.')
            return
        except ImportError:
            emit_line('DolphinDB client unavailable; skipping readiness wait.')
            return
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
            last_error = exc
            time.sleep(sleep_s)

    raise RuntimeError(f'DolphinDB not ready after {retries} attempts. Last error: {last_error}')


def _prepare_e2e_env(
    root: Path, args: SimpleNamespace, env: dict, evidence: EvidenceSession
) -> Optional[Path]:
    """Prepare e2e env."""
    merged_env, env_file = load_runtime_env(
        root=root,
        base_env=env,
        env_file=args.env_file,
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    env.clear()
    env.update(merged_env)
    if env_file:
        if evidence.log_handle:
            evidence.write(f'resolved_e2e_env_file={env_file}')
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
    return env_file


def _emit_verbose_output(
    args: SimpleNamespace,
    env: dict,
    evidence: EvidenceSession,
    resolved_e2e_env_file: Optional[Path],
) -> None:
    """Emit verbose output."""
    evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if args.include_e2e:
        if resolved_e2e_env_file is not None:
            evidence.emit(f'E2E env resolved from {resolved_e2e_env_file}.')
        else:
            evidence.emit(
                'E2E env not resolved; checked {0} then {1} unless overridden by --env-file.'.format(
                    INTEGRATION_ENV_LOCAL_REL,
                    INTEGRATION_ENV_EXAMPLE_REL,
                )
            )
    if evidence.evidence_dir:
        evidence.emit(f'Evidence log dir: {evidence.evidence_dir}')


def _example_paths(root: Path, include_e2e: bool) -> list:
    """Return example paths."""
    examples = [
        root / 'examples' / 'data_ingestion' / 'hybrid_storage.py',
        root / 'examples' / 'data_ingestion' / 'object_store.py',
        root / 'examples' / 'data_ingestion' / 'redis_snapshot.py',
        root / 'examples' / 'data_ingestion' / 'rdbms_connector.py',
        root / 'examples' / 'data_ingestion' / 'memmap_storage.py',
        root / 'examples' / 'data_ingestion' / 'dolphindb_timeseries.py',
        root / 'examples' / 'quant_scenarios' / 'fundamental_pit.py',
        root / 'examples' / 'quant_scenarios' / 'minute_bars.py',
        root / 'examples' / 'quant_scenarios' / 'tick_snapshot.py',
        root / 'examples' / 'cdc_and_pit' / 'cdc_to_pit.py',
        root / 'examples' / 'cdc_and_pit' / 'binlog_realtime.py',
        root / 'examples' / 'data_fusion' / 'multi_sink.py',
        root / 'examples' / 'data_fusion' / 'multi_source_fusion.py',
        root / 'examples' / 'data_fusion' / 'multi_source_pit.py',
        root / 'examples' / 'governance_and_quality' / 'datahub_integration.py',
        root / 'examples' / 'governance_and_quality' / 'quality_lineage.py',
        root / 'examples' / 'advanced_production' / 'monitoring.py',
        root / 'examples' / 'advanced_production' / 'governance.py',
        root / 'examples' / 'advanced_production' / 'streaming.py',
        root / 'examples' / 'advanced_production' / 'compliance.py',
        root / 'examples' / 'advanced_production' / 'feature_store.py',
    ]
    if include_e2e:
        examples.append(root / 'examples' / 'quant_scenarios' / 'daily_factor_pipeline.py')
    return examples


def _write_run_header(args: SimpleNamespace, evidence: EvidenceSession) -> None:
    """Write run header."""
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
    """Run examples."""
    execute = make_evidence_execute(evidence)
    for path in examples:
        if not path.exists():
            raise FileNotFoundError(f'Example not found: {path}')
        started_at = _utc_now()
        exit_code = run_labeled_command(
            'Running {0}'.format(path),
            [sys.executable, str(path)],
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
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
    """Write summary."""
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
    write_json_mapping(summary_path, summary, ensure_parent=True)
    return summary_path


def _finalize_evidence(
    evidence: EvidenceSession,
    args: SimpleNamespace,
    summary_entries: list,
    summary_path: Optional[Path],
    completed_ok: bool,
) -> None:
    """Return finalize evidence."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
