"""Data-platform delivery workflow control.

Responsibility: Run data-platform examples and golden-path delivery workflows from one command owner.
Usage: Run through ``di-effect repo workflow data-platform``.
Boundary: Workflow orchestration and evidence lifecycle only; examples own domain behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import cast

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT
from di_effect_tooling.repo.env.assembly import load_runtime_env
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env.resolution import resolve_env_file_layers
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.identifiers import normalize_execution_id
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_DATA_PLATFORM_EXAMPLES = (
    'examples/data_platform/ingestion/storage/hybrid.py',
    'examples/data_platform/ingestion/storage/object_store.py',
    'examples/data_platform/ingestion/connectors/redis.py',
    'examples/data_platform/ingestion/connectors/rdbms.py',
    'examples/data_platform/ingestion/storage/memmap.py',
    'examples/data_platform/ingestion/connectors/dolphindb.py',
    'examples/data_platform/quant/fundamental_pit.py',
    'examples/data_platform/quant/minute_bars.py',
    'examples/data_platform/quant/tick_snapshot.py',
    'examples/data_platform/cdc_pit/cdc_to_pit.py',
    'examples/data_platform/cdc_pit/binlog_realtime.py',
    'examples/data_platform/fusion/multi_sink.py',
    'examples/data_platform/fusion/multi_source_fusion.py',
    'examples/data_platform/fusion/multi_source_pit.py',
    'examples/data_platform/governance/datahub_integration.py',
    'examples/data_platform/governance/quality_lineage.py',
    'examples/data_platform/observability/pipeline_monitoring.py',
    'examples/data_platform/governance/catalog_access.py',
    'examples/data_platform/streaming/micro_batch.py',
    'examples/data_platform/governance/compliance.py',
    'examples/data_platform/feature_store/reference_pipeline.py',
)
_E2E_EXAMPLE = 'examples/data_platform/quant/daily_factor_pipeline.py'
_DOLPHINDB_WAIT_RETRIES = 30
_DOLPHINDB_WAIT_SLEEP_SECONDS = 2.0

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run data-platform workflow commands.', add_completion=False)


@app.command(help='Run the data-platform examples workflow.')
def examples(
    ctx: typer.Context,
    include_e2e: bool = typer.Option(False, '--include-e2e', help='Include e2e examples.'),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Emit verbose output.'),
    env_file: str | None = env_file_option(help_text='Environment file to load.'),
    evidence_dir: str | None = evidence_dir_option(help_text='Evidence directory.'),
    evidence_tag: str | None = evidence_tag_option(help_text='Evidence tag.'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the data-platform examples workflow."""
    return run_local_prepared_command(locals(), runner=run_examples)


@app.command('golden-path', help='Run the data-platform golden-path workflow.')
def golden_path(
    ctx: typer.Context,
    artifacts_dir: str = typer.Option(
        GOLDEN_PATH_ARTIFACTS_ROOT,
        '--artifacts-dir',
        help='Artifacts directory root.',
    ),
    run_id: str | None = typer.Option(None, '--run-id', help='Run identifier override.'),
    clean: bool = typer.Option(False, '--clean', help='Clean artifacts directory before running.'),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Emit verbose output.'),
    evidence_dir: str | None = evidence_dir_option(help_text='Evidence directory.'),
    evidence_tag: str | None = evidence_tag_option(help_text='Evidence tag.'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the data-platform golden-path workflow."""
    return run_local_prepared_command(locals(), runner=run_golden_path)


# ============================================================================
# Public API
# ============================================================================


def run_examples(args: RuntimeNamespace, *, root: Path | None = None) -> int:
    """Execute the data-platform examples workflow."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root_path = Path(root).resolve() if root is not None else repo_root()
    env = apply_pythonpath(root=root_path)
    evidence = EvidenceSession.from_args(
        root=root_path,
        args=args,
        log_name='data-platform-examples.log',
        metadata={'tool': 'data_platform_examples', 'include_e2e': bool(args.include_e2e)},
    )
    summary_entries: list[dict[str, object]] = []
    summary_path = None
    exit_code = 1
    try:
        resolved_e2e_env_file = None
        if bool(args.include_e2e):
            resolved_e2e_env_file = prepare_examples_e2e_env(root_path, args, env, evidence)
        if bool(args.verbose_output):
            _emit_examples_verbose(args, env, evidence, resolved_e2e_env_file)
        _write_examples_run_header(args, evidence)
        exit_code = _run_examples(
            _example_paths(root_path, bool(args.include_e2e)),
            root_path,
            env,
            evidence,
            summary_entries,
        )
        if exit_code == 0:
            evidence.emit('Data platform examples completed successfully.')
        return exit_code
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        evidence.emit(f'ERROR: {exc}')
        return exit_code
    finally:
        summary_path = _write_examples_summary(evidence, args, summary_entries)
        finalize_evidence_run(
            evidence,
            'data_platform_examples',
            exit_code=exit_code,
            extra={
                'include_e2e': bool(args.include_e2e),
                'summary': str(summary_path) if summary_path else None,
            },
        )


def prepare_examples_e2e_env(
    root: Path,
    args: RuntimeNamespace,
    env: dict[str, str],
    evidence: EvidenceSession,
) -> Path | None:
    """Resolve and merge the integration env needed by e2e examples."""
    merged_env, env_file = load_runtime_env(
        root=root,
        base_env=env,
        env_file=getattr(args, 'env_file', None),
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    env.clear()
    env.update(merged_env)
    if env_file and getattr(evidence, 'log_handle', None):
        evidence.write(f'resolved_e2e_env_file={env_file}')
    elif not env_file:
        record_assumption(
            getattr(evidence, 'evidence_dir', None),
            context='e2e env file not found',
            decision='use environment variables only',
            alternatives=['pass --env-file explicitly'],
            reason='continue e2e run without blocking on env file discovery',
            revisit=True,
        )
    if env.get('DI_EFFECT_IT_DOLPHINDB_URL') and not env.get('DI_EFFECT_E2E_USE_DOLPHINDB'):
        env['DI_EFFECT_E2E_USE_DOLPHINDB'] = '1'
    _wait_for_dolphindb(env, emit=evidence.emit)
    return env_file


def run_golden_path(args: RuntimeNamespace, *, root: Path | None = None) -> int:
    """Execute the data-platform golden path."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root_path = Path(root).resolve() if root is not None else repo_root()
    apply_sys_path(root_path)
    evidence = EvidenceSession.from_args(
        root=root_path,
        args=args,
        log_name='data-platform-golden-path.log',
        metadata={'tool': 'data_platform_golden_path'},
    )
    run_id = normalize_execution_id(
        args.run_id,
        default=utc_now_token(separator='_', suffix=''),
    )
    artifacts_root = Path(args.artifacts_dir)
    if not artifacts_root.is_absolute():
        artifacts_root = root_path / artifacts_root
    artifacts_dir = artifacts_root / run_id
    summary_path = artifacts_dir / 'golden-path-summary.json'
    exit_code = 1
    try:
        if bool(args.clean) and artifacts_dir.exists():
            import shutil

            shutil.rmtree(artifacts_dir)
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        if bool(args.verbose_output):
            evidence.emit(f'run_id={run_id}')
            evidence.emit(f'artifacts_dir={artifacts_dir}')
        payload = _run_a_share_fundamental_pit(artifacts_dir)
        write_json_document(
            summary_path,
            payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
            default=str,
            ensure_parent=True,
        )
        evidence.emit('Golden path completed successfully.')
        exit_code = 0
        return 0
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        evidence.emit(f'ERROR: {exc}')
        return exit_code
    finally:
        finalize_evidence_run(
            evidence,
            'data_platform_golden_path',
            exit_code=exit_code,
            extra={
                'run_id': run_id,
                'artifacts_dir': str(artifacts_dir),
                'summary': str(summary_path),
            },
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_examples_verbose(
    args: RuntimeNamespace,
    env: dict[str, str],
    evidence: EvidenceSession,
    resolved_e2e_env_file: Path | None,
) -> None:
    evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if bool(args.include_e2e) and resolved_e2e_env_file is not None:
        evidence.emit(f'E2E env resolved from {resolved_e2e_env_file}.')
    if getattr(evidence, 'evidence_dir', None):
        evidence.emit(f'Evidence log dir: {evidence.evidence_dir}')


def _example_paths(root: Path, include_e2e: bool) -> list[Path]:
    paths = [root / item for item in _DATA_PLATFORM_EXAMPLES]
    if include_e2e:
        paths.append(root / _E2E_EXAMPLE)
    return paths


def _write_examples_run_header(args: RuntimeNamespace, evidence: EvidenceSession) -> None:
    if not getattr(evidence, 'log_handle', None):
        return
    evidence.write(f'include_e2e={args.include_e2e}')
    if args.env_file:
        evidence.write(f'env_file={args.env_file}')


def _run_examples(
    examples: list[Path],
    root: Path,
    env: dict[str, str],
    evidence: EvidenceSession,
    summary_entries: list[dict[str, object]],
) -> int:
    execute = make_evidence_execute(evidence)
    for path in examples:
        if not path.exists():
            raise FileNotFoundError(f'Example not found: {path}')
        started_at = utc_now_token(separator='T', suffix='Z')
        exit_code = run_labeled_command(
            f'Running {path}',
            [sys.executable, str(path)],
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        finished_at = utc_now_token(separator='T', suffix='Z')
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


def _write_examples_summary(
    evidence: EvidenceSession,
    args: RuntimeNamespace,
    summary_entries: list[dict[str, object]],
) -> Path | None:
    evidence_dir = getattr(evidence, 'evidence_dir', None)
    if not evidence_dir:
        return None
    summary_path = Path(evidence_dir) / 'data-platform-examples.json'
    write_json_mapping(
        summary_path,
        {
            'started_at': summary_entries[0]['started_at']
            if summary_entries
            else utc_now_token(separator='_', suffix=''),
            'finished_at': utc_now_token(separator='_', suffix=''),
            'include_e2e': bool(args.include_e2e),
            'env_file': args.env_file,
            'runs': summary_entries,
        },
        ensure_parent=True,
        sort_keys=True,
    )
    return summary_path


def _wait_for_dolphindb(env: dict[str, str], *, emit: Callable[[str], None]) -> None:
    if not env.get('DI_EFFECT_IT_DOLPHINDB_URL'):
        return
    if str(env.get('DI_EFFECT_E2E_USE_DOLPHINDB') or '').lower() not in {'1', 'true', 'yes'}:
        return
    if str(env.get('DI_EFFECT_E2E_SKIP_DOLPHINDB_WAIT') or '').lower() in {'1', 'true', 'yes'}:
        return
    url = str(env.get('DI_EFFECT_IT_DOLPHINDB_URL') or '')
    user = env.get('DI_EFFECT_IT_DOLPHINDB_USER')
    password = env.get('DI_EFFECT_IT_DOLPHINDB_PASSWORD')
    retries = _env_int(env, 'DI_EFFECT_E2E_DOLPHINDB_RETRIES', _DOLPHINDB_WAIT_RETRIES)
    sleep_seconds = _env_float(
        env,
        'DI_EFFECT_E2E_DOLPHINDB_SLEEP',
        _DOLPHINDB_WAIT_SLEEP_SECONDS,
    )
    last_error = None
    for attempt in range(1, max(retries, 1) + 1):
        try:
            _probe_dolphindb(url, user, password)
            if attempt > 1:
                emit(f'DolphinDB ready after {attempt} attempts.')
            return
        except DependencyError:
            emit('DolphinDB client unavailable; skipping readiness wait.')
            return
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
            last_error = exc
            time.sleep(sleep_seconds)
    raise RuntimeError(f'DolphinDB not ready after {retries} attempts. Last error: {last_error}')


def _probe_dolphindb(url: str, user: str | None, password: str | None) -> None:
    session = create_dolphindb_session(url, user=user, password=password)
    try:
        runner = getattr(session, 'run', None) or getattr(session, 'execute', None)
        if callable(runner):
            cast(Callable[[str], object], runner)('1+1')
    finally:
        closer = getattr(session, 'close', None)
        if callable(closer):
            cast(Callable[[], object], closer)()


def _env_int(env: dict[str, str], key: str, default: int) -> int:
    try:
        return int(str(env.get(key, default)))
    except ValueError:
        return default


def _env_float(env: dict[str, str], key: str, default: float) -> float:
    try:
        return float(str(env.get(key, default)))
    except ValueError:
        return default


def _run_a_share_fundamental_pit(artifacts_dir: Path) -> dict[str, object]:
    module = importlib.import_module('examples.data_platform.quant._fundamental_pit.runner')
    run_a_share_fundamental_pit = module.run_a_share_fundamental_pit
    return dict(run_a_share_fundamental_pit(base_dir=artifacts_dir, keep_artifacts=True))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
