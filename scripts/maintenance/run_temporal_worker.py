"""Run Temporal command worker for autonomous scheduler dispatch."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import subprocess
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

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

try:  # pragma: no cover - import availability is runtime-dependent
    from temporalio import activity as _temporal_activity
    from temporalio import workflow as _temporal_workflow
except Exception:  # pragma: no cover - import availability is runtime-dependent
    _temporal_activity = None
    _temporal_workflow = None

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    address='temporal:7233',
    namespace='default',
    task_queue='di-effect-command',
    activity_timeout_seconds=3600,
    execution_result_char_limit=3000,
)
_WORKER_RUNTIME: Dict[str, Any] = {
    'work_root': Path('.'),
    'activity_timeout_seconds': int(_DEFAULTS.activity_timeout_seconds),
    'execution_result_char_limit': int(_DEFAULTS.execution_result_char_limit),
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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal worker."""
    args = SimpleNamespace(
        address=address,
        namespace=namespace,
        task_queue=task_queue,
        activity_timeout_seconds=activity_timeout_seconds,
        execution_result_char_limit=execution_result_char_limit,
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


def _run_shell_command_activity_impl(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute submitted shell command payload."""
    command = _normalize_command(payload.get('command'))
    started_at = _utc_now()
    if not command:
        return {
            'status': 'failed',
            'reason': 'command_missing',
            'started_at': started_at,
            'finished_at': _utc_now(),
            'exit_code': 2,
            'command': [],
            'stdout': '',
            'stderr': '',
        }
    work_root = _WORKER_RUNTIME.get('work_root')
    cwd = work_root if isinstance(work_root, Path) else repo_root()
    configured_timeout = _int_value(_WORKER_RUNTIME.get('activity_timeout_seconds')) or 3600
    requested_timeout = _int_value(payload.get('activity_timeout_seconds'))
    timeout_seconds = max(30, int(requested_timeout if requested_timeout is not None else configured_timeout))
    try:
        result = run_command(
            list(command),
            cwd=cwd,
            check=False,
            capture_output=True,
            timeout=float(timeout_seconds),
        )
    except subprocess.TimeoutExpired as exc:
        result_limit = _int_value(_WORKER_RUNTIME.get('execution_result_char_limit')) or 3000
        return {
            'status': 'failed',
            'reason': 'command_timed_out',
            'started_at': started_at,
            'finished_at': _utc_now(),
            'exit_code': 124,
            'command': list(command),
            'stdout': _truncate(_coerce_text(exc.stdout), limit=max(200, int(result_limit))),
            'stderr': _truncate(_coerce_text(exc.stderr), limit=max(200, int(result_limit))),
            'timed_out': True,
            'activity_timeout_seconds': timeout_seconds,
        }
    result_limit = _int_value(_WORKER_RUNTIME.get('execution_result_char_limit')) or 3000
    exit_code = int(result.returncode)
    return {
        'status': 'success' if exit_code == 0 else 'failed',
        'reason': '' if exit_code == 0 else 'command_failed',
        'started_at': started_at,
        'finished_at': _utc_now(),
        'exit_code': exit_code,
        'command': list(command),
        'stdout': _truncate(str(result.stdout or ''), limit=max(200, int(result_limit))),
        'stderr': _truncate(str(result.stderr or ''), limit=max(200, int(result_limit))),
        'timed_out': False,
        'activity_timeout_seconds': timeout_seconds,
    }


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

    @_temporal_workflow.defn(name='di-effect.command')
    class CommandWorkflow:
        """Temporal workflow for command execution."""

        @_temporal_workflow.run
        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Execute one command activity."""
            configured = _int_value(_WORKER_RUNTIME.get('activity_timeout_seconds')) or 3600
            requested = _int_value(payload.get('activity_timeout_seconds'))
            timeout_seconds = max(30, int(requested if requested is not None else configured))
            return await _temporal_workflow.execute_activity(
                run_shell_command_activity,
                payload,
                start_to_close_timeout=timedelta(seconds=timeout_seconds),
                schedule_to_close_timeout=timedelta(seconds=timeout_seconds),
            )

else:

    class CommandWorkflow:
        """Fallback workflow when Temporal SDK is unavailable."""

        async def run(self, payload: Dict[str, Any]) -> Dict[str, Any]:
            """Fallback workflow when Temporal SDK is unavailable."""
            _ = payload
            raise ImportError('temporalio is required for CommandWorkflow')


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
) -> None:
    """Run Temporal worker event loop."""
    if _temporal_activity is None or _temporal_workflow is None:
        raise ImportError('temporalio is required to run Temporal worker')

    from temporalio.client import Client
    from temporalio.worker import UnsandboxedWorkflowRunner
    from temporalio.worker import Worker

    _WORKER_RUNTIME['work_root'] = repo_root()
    _WORKER_RUNTIME['activity_timeout_seconds'] = int(activity_timeout_seconds)
    _WORKER_RUNTIME['execution_result_char_limit'] = int(execution_result_char_limit)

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
        workflows=[CommandWorkflow],
        activities=[run_shell_command_activity],
        workflow_runner=UnsandboxedWorkflowRunner(),
    )
    await worker.run()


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


def _coerce_text(raw: object) -> str:
    """Normalize TimeoutExpired stdout/stderr payload to text."""
    if raw is None:
        return ''
    if isinstance(raw, bytes):
        return raw.decode('utf-8', errors='replace')
    return str(raw)


def _int_value(raw: object) -> Optional[int]:
    """Convert value to int when possible."""
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _run_async(coro):  # type: ignore[no-untyped-def]
    """Run coroutine with Python 3.6+ compatibility."""
    runner = getattr(asyncio, 'run', None)
    if callable(runner):
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _run_in_thread(func, *args, **kwargs):  # type: ignore[no-untyped-def]
    """Run blocking callable in thread with Python 3.6+ compatibility."""
    to_thread = getattr(asyncio, 'to_thread', None)
    if callable(to_thread):
        return await to_thread(func, *args, **kwargs)
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: func(*args, **kwargs))


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI app."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
