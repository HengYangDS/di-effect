"""Run Temporal shadow worker for APScheduler-to-Temporal dual-run."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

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
_DEFAULTS = SimpleNamespace(
    address='temporal:7233',
    namespace='default',
    task_queue='di-effect-shadow',
    activity_timeout_seconds=1800,
    execution_result_char_limit=3000,
)

app = typer.Typer(help='Run Temporal shadow worker.', add_completion=False)


# ============================================================================
# CLI
# ============================================================================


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
    """Run Temporal shadow worker."""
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
        emit_line('Temporal shadow worker unavailable: {0}'.format(exc))
        return 2
    except Exception as exc:  # pragma: no cover - defensive
        emit_line('Temporal shadow worker failed: {0}'.format(exc))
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
    from temporalio import activity
    from temporalio import workflow
    from temporalio.client import Client
    from temporalio.worker import Worker

    work_root = repo_root()

    @activity.defn(name='di-effect.shadow.run_shell_command')
    def run_shell_command(payload: Dict[str, object]) -> Dict[str, object]:
        """Execute submitted shell command for shadow parity."""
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
        result = run_command(list(command), cwd=work_root, check=False, capture_output=True)
        return {
            'status': 'success' if int(result.returncode) == 0 else 'failed',
            'reason': '',
            'started_at': started_at,
            'finished_at': _utc_now(),
            'exit_code': int(result.returncode),
            'command': list(command),
            'stdout': _truncate(str(result.stdout or ''), limit=execution_result_char_limit),
            'stderr': _truncate(str(result.stderr or ''), limit=execution_result_char_limit),
        }

    @workflow.defn(name='di-effect.shadow.command')
    class _ShadowCommandWorkflow:
        @workflow.run
        async def run(self, payload: Dict[str, object]) -> Dict[str, object]:
            timeout_seconds = _int_value(payload.get('activity_timeout_seconds'))
            timeout_seconds = (
                max(30, int(timeout_seconds))
                if timeout_seconds is not None
                else max(30, int(activity_timeout_seconds))
            )
            return await workflow.execute_activity(
                run_shell_command,
                payload,
                start_to_close_timeout=timedelta(seconds=timeout_seconds),
                schedule_to_close_timeout=timedelta(seconds=timeout_seconds),
            )

    client = await Client.connect(address, namespace=namespace)
    emit_line(
        'Temporal shadow worker running address={0} namespace={1} task_queue={2}'.format(
            address,
            namespace,
            task_queue,
        )
    )
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[_ShadowCommandWorkflow],
        activities=[run_shell_command],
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


def _utc_now() -> str:
    """Return ISO UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


if __name__ == '__main__':
    raise SystemExit(run_app(app))
