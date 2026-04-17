"""Run Temporal command worker for autonomous scheduler execution."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextlib
import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Callable
from typing import Coroutine
from typing import Dict
from typing import List
from typing import Optional
from typing import TypeVar
from typing import cast

import di_effect_tooling.repo.chronicle_runtime as chronicle_runtime
from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import load_repo_env_values
from di_effect_tooling.repo.root import repo_root

try:  # pragma: no cover - import availability is runtime-dependent
    from temporalio import activity as _temporal_activity  # type: ignore[import]
    from temporalio import workflow as _temporal_workflow
except Exception:  # pragma: no cover - import availability is runtime-dependent
    _temporal_activity = None
    _temporal_workflow = None

try:  # pragma: no cover - import availability is runtime-dependent
    from temporalio.exceptions import (  # type: ignore[import]
        ApplicationError as _TemporalApplicationError,
    )
except Exception:  # pragma: no cover - import availability is runtime-dependent
    _TemporalApplicationError = None

# ============================================================================
# Config
# ============================================================================


def _load_temporal_worker_logic_module():
    """Load Temporal worker workflow metadata lazily for CLI execution."""
    return import_module('di_effect_orchestration.temporal_autonomy')


SCRIPT_ROOT = bootstrap_script(Path(__file__))
temporal_worker_logic = _load_temporal_worker_logic_module()
_TEMPORAL_WORKER_ADDRESS_ENV = 'TEMPORAL_WORKER_ADDRESS'
_TEMPORAL_NAMESPACE_ENV = 'TEMPORAL_NAMESPACE'
_TEMPORAL_TASK_QUEUE_ENV = 'TEMPORAL_TASK_QUEUE'
_TEMPORAL_ACTIVITY_TIMEOUT_SECONDS_ENV = 'TEMPORAL_ACTIVITY_TIMEOUT_SECONDS'
_TEMPORAL_WORKER_HEARTBEAT_PATH_ENV = 'TEMPORAL_WORKER_HEARTBEAT_PATH'
_TEMPORAL_WORKER_HEARTBEAT_SECONDS_ENV = 'TEMPORAL_WORKER_HEARTBEAT_SECONDS'
_DEFAULT_WORKER_ADDRESS = 'temporal:7233'
_DEFAULT_WORKER_NAMESPACE = 'di-effect'
_DEFAULT_WORKER_TASK_QUEUE = 'di-effect-command'
_DEFAULT_ACTIVITY_TIMEOUT_SECONDS = 3600
_DEFAULT_EXECUTION_RESULT_CHAR_LIMIT = 3000
_DEFAULT_HEARTBEAT_SECONDS = 15
_T = TypeVar('_T')


def _optional_text(value: object) -> Optional[str]:
    """Normalize one text value to ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _load_repo_env_defaults() -> Dict[str, str]:
    """Load tracked repo env defaults for worker runtime fallbacks."""
    try:
        loaded = load_repo_env_values(repo_root())
    except Exception:
        return {}
    return {str(key): str(value) for key, value in loaded.items()}


_REPO_ENV_DEFAULTS = _load_repo_env_defaults()


def _resolve_string_default(
    env_key: str,
    fallback: str,
    *,
    repo_env: Optional[Dict[str, str]] = None,
) -> str:
    """Resolve one string default from process env, repo env, or fallback."""
    env_value = _optional_text(os.environ.get(env_key))
    if env_value:
        return env_value
    active_repo_env = _REPO_ENV_DEFAULTS if repo_env is None else repo_env
    repo_value = _optional_text(active_repo_env.get(env_key))
    if repo_value:
        return repo_value
    return fallback


def _resolve_int_default(
    env_key: str,
    fallback: int,
    *,
    minimum: int,
    repo_env: Optional[Dict[str, str]] = None,
) -> int:
    """Resolve one integer default from process env, repo env, or fallback."""
    raw = _optional_text(os.environ.get(env_key))
    if raw is None:
        active_repo_env = _REPO_ENV_DEFAULTS if repo_env is None else repo_env
        raw = _optional_text(active_repo_env.get(env_key))
    if raw is None:
        return int(fallback)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return int(fallback)
    if value < int(minimum):
        return int(fallback)
    return value


_DEFAULTS = SimpleNamespace(
    address=_resolve_string_default(_TEMPORAL_WORKER_ADDRESS_ENV, _DEFAULT_WORKER_ADDRESS),
    namespace=_resolve_string_default(_TEMPORAL_NAMESPACE_ENV, _DEFAULT_WORKER_NAMESPACE),
    task_queue=_resolve_string_default(_TEMPORAL_TASK_QUEUE_ENV, _DEFAULT_WORKER_TASK_QUEUE),
    activity_timeout_seconds=_resolve_int_default(
        _TEMPORAL_ACTIVITY_TIMEOUT_SECONDS_ENV,
        _DEFAULT_ACTIVITY_TIMEOUT_SECONDS,
        minimum=30,
    ),
    execution_result_char_limit=_DEFAULT_EXECUTION_RESULT_CHAR_LIMIT,
    heartbeat_path=_resolve_string_default(
        _TEMPORAL_WORKER_HEARTBEAT_PATH_ENV,
        AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_JSON,
    ),
    heartbeat_seconds=_resolve_int_default(
        _TEMPORAL_WORKER_HEARTBEAT_SECONDS_ENV,
        _DEFAULT_HEARTBEAT_SECONDS,
        minimum=5,
    ),
)
_WORKER_RUNTIME: Dict[str, Any] = {
    'work_root': Path('.'),
    'activity_timeout_seconds': int(_DEFAULTS.activity_timeout_seconds),
    'execution_result_char_limit': int(_DEFAULTS.execution_result_char_limit),
    'runtime_fact_path': Path(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL),
    'chronicle_path': Path(chronicle_runtime.CHRONICLE_JSONL_REL),
    'heartbeat_path': Path(_DEFAULTS.heartbeat_path),
    'heartbeat_seconds': int(_DEFAULTS.heartbeat_seconds),
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Temporal worker.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    address: str = typer.Option(_DEFAULTS.address, '--address'),
    namespace: str = typer.Option(_DEFAULTS.namespace, '--namespace'),
    task_queue: str = typer.Option(_DEFAULTS.task_queue, '--task-queue'),
    activity_timeout_seconds: int = typer.Option(
        _DEFAULTS.activity_timeout_seconds,
        '--activity-timeout-seconds',
        min=30,
    ),
    execution_result_char_limit: int = typer.Option(
        _DEFAULTS.execution_result_char_limit,
        '--execution-result-char-limit',
        min=200,
    ),
    heartbeat_path: str = typer.Option(
        _DEFAULTS.heartbeat_path,
        '--heartbeat-path',
        help='Worker heartbeat JSON path (repo-relative by default).',
    ),
    heartbeat_seconds: int = typer.Option(
        _DEFAULTS.heartbeat_seconds,
        '--heartbeat-seconds',
        min=5,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal worker."""
    args = prepare_cli_args(
        ctx,
        address=address,
        namespace=namespace,
        task_queue=task_queue,
        activity_timeout_seconds=activity_timeout_seconds,
        execution_result_char_limit=execution_result_char_limit,
        heartbeat_path=heartbeat_path,
        heartbeat_seconds=heartbeat_seconds,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run_shell_command_activity_impl(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute submitted shell command payload."""
    command = _normalize_command(payload.get('command'))
    started_at = _utc_now()
    if not command:
        record = temporal_worker_logic.build_execution_record(
            command=[],
            exit_code=2,
            started_at=started_at,
            finished_at=_utc_now(),
            context=payload,
        )
        _append_runtime_fact_record(payload=payload, result=record)
        return cast(Dict[str, Any], record)
    work_root = _WORKER_RUNTIME.get('work_root')
    cwd = work_root if isinstance(work_root, Path) else repo_root()
    configured_timeout = _int_value(_WORKER_RUNTIME.get('activity_timeout_seconds')) or 3600
    requested_timeout = _int_value(payload.get('activity_timeout_seconds'))
    timeout_seconds = max(
        30, int(requested_timeout if requested_timeout is not None else configured_timeout)
    )
    result = run_timed_command(
        list(command),
        cwd=cwd,
        timeout=float(timeout_seconds),
    )
    result_limit = _int_value(_WORKER_RUNTIME.get('execution_result_char_limit')) or 3000
    record = temporal_worker_logic.build_execution_record(
        command=list(command),
        exit_code=int(result.returncode),
        started_at=started_at,
        finished_at=_utc_now(),
        stdout=_truncate(str(result.stdout or ''), limit=max(200, int(result_limit))),
        stderr=_truncate(str(result.stderr or ''), limit=max(200, int(result_limit))),
        timed_out=bool(result.timed_out),
        elapsed_seconds=float(result.elapsed),
        timeout_seconds=timeout_seconds,
        context=payload,
    )
    _append_runtime_fact_record(payload=payload, result=record)
    return cast(Dict[str, Any], record)


if _temporal_activity is not None:  # pragma: no branch - availability switch

    @_temporal_activity.defn(name='di-effect.run_shell_command')
    async def run_shell_command_activity(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Temporal activity wrapper for command execution."""
        return await _run_in_thread(_run_shell_command_activity_impl, payload)

else:

    async def run_shell_command_activity(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback activity when Temporal SDK is unavailable."""
        _ = payload
        raise ImportError('temporalio is required for run_shell_command_activity')


if _temporal_workflow is not None:  # pragma: no branch - availability switch

    async def _execute_command_workflow_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute one command payload via run_shell_command_activity."""
        payload_with_runtime = _workflow_runtime_payload(payload)
        configured = _int_value(_WORKER_RUNTIME.get('activity_timeout_seconds')) or 3600
        requested = _int_value(payload_with_runtime.get('activity_timeout_seconds'))
        timeout_seconds = max(30, int(requested if requested is not None else configured))
        result = await _temporal_workflow.execute_activity(
            run_shell_command_activity,
            payload_with_runtime,
            start_to_close_timeout=timedelta(seconds=timeout_seconds),
            schedule_to_close_timeout=timedelta(seconds=timeout_seconds),
        )
        result_payload = cast(Dict[str, Any], result)
        retryable_exc = _build_retryable_failure_exception(result_payload)
        if retryable_exc is not None:
            raise retryable_exc
        return result_payload

    @_temporal_workflow.defn(name='di-effect.command')
    class CommandWorkflow:
        """Backward-compatible generic command workflow."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the generic command payload."""
            return await _execute_command_workflow_payload(payload)

    @_temporal_workflow.defn(name='di-effect.single-agent-cycle')
    class SingleAgentCycleWorkflow:
        """Dedicated workflow for single-agent delivery cycle."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the single-agent-cycle payload."""
            return await _execute_command_workflow_payload(payload)

    @_temporal_workflow.defn(name='di-effect.opportunity-discovery')
    class OpportunityDiscoveryWorkflow:
        """Dedicated workflow for opportunity discovery lane."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the opportunity-discovery payload."""
            return await _execute_command_workflow_payload(payload)

    @_temporal_workflow.defn(name='di-effect.learning-tune')
    class LearningTuneWorkflow:
        """Dedicated workflow for learning tune lane."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the learning-tune payload."""
            return await _execute_command_workflow_payload(payload)

    @_temporal_workflow.defn(name='di-effect.learning-ingest')
    class LearningIngestWorkflow:
        """Dedicated workflow for learning ingest lane."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the learning-ingest payload."""
            return await _execute_command_workflow_payload(payload)

    @_temporal_workflow.defn(name='di-effect.learning-memory-maintenance')
    class LearningMemoryMaintenanceWorkflow:
        """Dedicated workflow for learning memory maintenance lane."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute the learning-memory-maintenance payload."""
            return await _execute_command_workflow_payload(payload)

    _WORKFLOW_DEFINITIONS = [
        CommandWorkflow,
        SingleAgentCycleWorkflow,
        OpportunityDiscoveryWorkflow,
        LearningTuneWorkflow,
        LearningIngestWorkflow,
        LearningMemoryMaintenanceWorkflow,
    ]

else:

    class _FallbackCommandWorkflow:
        """Fallback workflow when Temporal SDK is unavailable."""

        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Fallback workflow when Temporal SDK is unavailable."""
            _ = payload
            raise ImportError('temporalio is required for CommandWorkflow')

    _WORKFLOW_DEFINITIONS = [_FallbackCommandWorkflow]


def _run(args: SimpleNamespace) -> int:
    """Run worker main loop."""
    try:
        _run_async(
            _run_worker_async(
                address=str(args.address).strip(),
                namespace=str(args.namespace).strip(),
                task_queue=str(args.task_queue).strip(),
                activity_timeout_seconds=max(30, int(args.activity_timeout_seconds)),
                execution_result_char_limit=max(200, int(args.execution_result_char_limit)),
                heartbeat_path=str(args.heartbeat_path).strip(),
                heartbeat_seconds=max(5, int(args.heartbeat_seconds)),
            )
        )
    except ImportError as exc:
        emit_line('Temporal worker unavailable: {0}'.format(exc))
        return 2
    except Exception as exc:  # pragma: no cover - defensive
        emit_line('Temporal worker failed: {0}'.format(exc))
        return 1
    return 0


async def _run_worker_async(  # noqa: PLR0913
    *,
    address: str,
    namespace: str,
    task_queue: str,
    activity_timeout_seconds: int,
    execution_result_char_limit: int,
    heartbeat_path: str,
    heartbeat_seconds: int,
) -> None:
    """Run Temporal worker event loop."""
    if _temporal_activity is None or _temporal_workflow is None:
        raise ImportError('temporalio is required to run Temporal worker')

    from temporalio.client import Client  # type: ignore[import]
    from temporalio.worker import UnsandboxedWorkflowRunner  # type: ignore[import]
    from temporalio.worker import Worker

    _WORKER_RUNTIME['work_root'] = repo_root()
    _WORKER_RUNTIME['activity_timeout_seconds'] = int(activity_timeout_seconds)
    _WORKER_RUNTIME['execution_result_char_limit'] = int(execution_result_char_limit)
    _WORKER_RUNTIME['runtime_fact_path'] = _resolve_runtime_fact_path()
    _WORKER_RUNTIME['chronicle_path'] = _resolve_chronicle_path()
    _WORKER_RUNTIME['heartbeat_path'] = _resolve_heartbeat_path(heartbeat_path)
    _WORKER_RUNTIME['heartbeat_seconds'] = int(heartbeat_seconds)

    client = await Client.connect(address, namespace=namespace)
    emit_line(
        'Temporal worker running address={0} namespace={1} task_queue={2}'.format(
            address,
            namespace,
            task_queue,
        )
    )
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=list(_WORKFLOW_DEFINITIONS),
        activities=[run_shell_command_activity],
        workflow_runner=UnsandboxedWorkflowRunner(),
    )
    resolved_heartbeat = _resolve_heartbeat_path(heartbeat_path)
    _write_worker_heartbeat(
        path=resolved_heartbeat,
        address=address,
        namespace=namespace,
        task_queue=task_queue,
        state='starting',
    )
    heartbeat_task = asyncio.create_task(
        _heartbeat_loop(
            path=resolved_heartbeat,
            address=address,
            namespace=namespace,
            task_queue=task_queue,
            interval_seconds=max(5, int(heartbeat_seconds)),
        )
    )
    try:
        await worker.run()
    finally:
        heartbeat_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await heartbeat_task
        _write_worker_heartbeat(
            path=resolved_heartbeat,
            address=address,
            namespace=namespace,
            task_queue=task_queue,
            state='stopped',
        )


async def _heartbeat_loop(  # noqa: PLR0913
    *,
    path: Path,
    address: str,
    namespace: str,
    task_queue: str,
    interval_seconds: int,
) -> None:
    """Continuously write worker heartbeat until cancelled."""
    while True:
        _write_worker_heartbeat(
            path=path,
            address=address,
            namespace=namespace,
            task_queue=task_queue,
            state='running',
        )
        await asyncio.sleep(max(5, int(interval_seconds)))


def _resolve_heartbeat_path(raw: str) -> Path:
    """Resolve heartbeat path as absolute path."""
    candidate = Path(str(raw or '').strip() or str(_DEFAULTS.heartbeat_path))
    if candidate.is_absolute():
        return candidate
    return cast(Path, repo_root()) / candidate


def _resolve_runtime_fact_path() -> Path:
    """Resolve the canonical runtime fact stream path as absolute path."""
    return cast(Path, repo_root()) / Path(str(AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL))


def _resolve_chronicle_path() -> Path:
    """Resolve the canonical shared chronicle path for the active checkout."""
    chronicle_path = _WORKER_RUNTIME.get('chronicle_path')
    if isinstance(chronicle_path, Path) and chronicle_path.is_absolute():
        return chronicle_path
    return cast(Path, chronicle_runtime.resolve_shared_chronicle_file(cast(Path, repo_root())))


def _write_worker_heartbeat(  # noqa: PLR0913
    *,
    path: Path,
    address: str,
    namespace: str,
    task_queue: str,
    state: str,
) -> None:
    """Write worker heartbeat snapshot JSON."""
    payload = {
        'generated_at': _utc_now(),
        'state': str(state),
        'address': str(address),
        'namespace': str(namespace),
        'task_queue': str(task_queue),
    }
    write_json_mapping(path, payload, indent=None, ensure_parent=True)


def _append_runtime_fact_record(*, payload: Dict[str, Any], result: Dict[str, Any]) -> None:
    """Append runtime fact JSONL fallback and chronicle rows best-effort."""
    runtime_fact_path = _WORKER_RUNTIME.get('runtime_fact_path')
    path = (
        runtime_fact_path if isinstance(runtime_fact_path, Path) else _resolve_runtime_fact_path()
    )
    row = temporal_worker_logic.build_runtime_fact_record(payload=payload, result=result)
    with contextlib.suppress(OSError):
        append_jsonl_mapping(path, row, ensure_parent=True, sort_keys=True)
    _append_chronicle_record(payload=payload, result=result, runtime_fact=row)


def _append_chronicle_record(
    *,
    payload: Dict[str, Any],
    result: Dict[str, Any],
    runtime_fact: Dict[str, Any],
) -> None:
    """Append one canonical chronicle execution row best-effort."""
    chronicle_path = _resolve_chronicle_path()
    row = chronicle_runtime.project_execution_chronicle_event(
        runtime='temporal',
        source='temporal_worker',
        payload=payload,
        result=result,
        runtime_fact=runtime_fact,
    )
    try:
        append_jsonl_mapping(chronicle_path, row, ensure_parent=True, sort_keys=True)
    except OSError:
        return


def _normalize_command(raw: object) -> List[str]:
    """Normalize command input as list of strings."""
    if isinstance(raw, str):
        text = raw.strip()
        return [text] if text else []
    if isinstance(raw, (list, tuple)):
        command: List[str] = []
        for item in raw:
            normalized = str(item).strip()
            if normalized:
                command.append(normalized)
        return command
    return []


def _truncate(text: str, *, limit: int) -> str:
    """Truncate output payload for workflow result size control."""
    if len(text) <= limit:
        return text
    return text[:limit] + '\n...[truncated]...'


def _int_value(raw: object) -> Optional[int]:
    """Convert value to int when possible."""
    if isinstance(raw, bool):
        return int(raw)
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(raw)
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError:
            return None
    return None


def _build_retryable_failure_exception(result: object) -> Optional[BaseException]:
    """Build retryable workflow exception for transient command failures."""
    return cast(
        Optional[BaseException],
        temporal_worker_logic.build_retryable_failure_exception(
            result=result,
            application_error_cls=_TemporalApplicationError,
        ),
    )


def _workflow_runtime_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Attach workflow runtime identifiers to one activity payload when available."""
    enriched = dict(payload)
    info_getter = getattr(_temporal_workflow, 'info', None)
    if not callable(info_getter):
        return enriched
    try:
        info = info_getter()
    except Exception:
        return enriched
    workflow_id = str(getattr(info, 'workflow_id', '') or enriched.get('workflow_id') or '').strip()
    run_id = str(getattr(info, 'run_id', '') or '').strip()
    if workflow_id:
        enriched['workflow_id'] = workflow_id
    if run_id:
        enriched['run_id'] = run_id
    return enriched


def _run_async(coro: Coroutine[Any, Any, _T]) -> _T:
    """Run coroutine with Python 3.6+ compatibility."""
    runner = getattr(asyncio, 'run', None)
    if callable(runner):
        return cast(_T, runner(coro))
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _run_in_thread(func: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
    """Run blocking callable in thread with Python 3.6+ compatibility."""
    to_thread = getattr(asyncio, 'to_thread', None)
    if callable(to_thread):
        return cast(_T, await to_thread(func, *args, **kwargs))
    loop = asyncio.get_event_loop()
    return cast(_T, await loop.run_in_executor(None, lambda: func(*args, **kwargs)))


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI app."""
    return cast(int, run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
