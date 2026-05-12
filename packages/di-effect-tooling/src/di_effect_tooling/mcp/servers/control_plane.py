"""MCP server for control-plane automation commands.

Responsibility: Expose control-plane CLI commands via MCP tools.
Usage: Run as an MCP server process for control-plane orchestration.
Boundary: Executes local CLI subprocesses only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.events.stream.descriptor import apply_event_stream_poll_contract
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_values
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.mcp.runtime.control_plane.preflight import mutation_preflight_payload
from di_effect_tooling.mcp.servers.shared.checkout import SERVER_CONVERGENCE_EXIT_CODE
from di_effect_tooling.mcp.servers.shared.checkout import activate_server_checkout
from di_effect_tooling.mcp.servers.shared.checkout import server_repo_paths_checkout_drift_payload
from di_effect_tooling.mcp.servers.shared.dependency import fastmcp
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.mcp.servers.shared.paths import build_repo_paths
from di_effect_tooling.mcp.servers.shared.runtime import ensure_env
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_callback
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_entrypoint
from di_effect_tooling.mcp.servers.shared.state import append_mcp_tool_invocation_event
from di_effect_tooling.process.commands.argv import build_control_plane_cli_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-control-plane'
MODULE_NAME = 'di_effect_tooling.mcp.servers.control_plane'
_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_SERVER_ACTIVE_ROOT'
_MUTATION_PREFLIGHT_EXIT_CODE = 2
_STATUS_SURFACE_KEYS = (
    'summary',
    'execution_mode',
    'convergence',
    'directive',
    'sync_state',
    'awareness',
    'warnings',
    'tasks',
)
_STRUCTURED_SURFACE_KEYS = (
    *_STATUS_SURFACE_KEYS,
    'event_stream',
    'delta_state',
    'changed',
    'poll_action',
    'since_token',
    'token',
    'sync_poll',
    'sync_token',
    'post_mutation_sync_command',
    'post_mutation_sync_failed',
    'post_mutation_sync_error',
    'suggestions',
    'action',
    'status',
    'blocked',
    'blocking_reasons',
    'remediation',
    'task_id',
    'available',
    'message',
    'score',
    'coordination_actions',
    'state_projection',
    'leased',
    'server_convergence',
)
mcp = fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect control-plane MCP server.', add_completion=False)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    root: Optional[str] = typer.Option(
        None,
        '--root',
        help='Repo root (default: auto-detected).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Run the MCP server."""
    run_cli_mcp_server_callback(
        mcp=mcp,
        ctx=ctx,
        root=root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
        activate_repo_paths=_activate_repo_paths,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@mcp.tool(name='control_plane_doctor')
def _control_plane_doctor(json_lines: bool = True) -> Dict[str, object]:
    args = ['doctor']
    _append_json_output_arg(args, json_lines=json_lines)
    return _project_structured_surface(
        _run_control_plane(args, json_lines=json_lines, json_output=not json_lines)
    )


@mcp.tool(name='control_plane_focus')
def _control_plane_focus(
    json_lines: bool = True,
    lease: bool = False,
    explain: bool = False,
) -> Dict[str, object]:
    args = ['focus']
    if lease:
        args.append('--lease')
    if explain:
        args.append('--explain')
    _append_json_output_arg(args, json_lines=json_lines)
    if lease:
        return _project_structured_surface(
            _run_preflighted_mutation(
                args,
                action_label='focus lease acquisition',
                focus_result=True,
                leased=False,
                json_lines=json_lines,
                json_output=not json_lines,
            )
        )
    return _project_structured_surface(
        _run_control_plane(args, json_lines=json_lines, json_output=not json_lines)
    )


@mcp.tool(name='control_plane_observe')
def _control_plane_observe(
    task_ids: Optional[List[str]] = None,
    refs: Optional[List[str]] = None,
    json_lines: bool = False,
) -> Dict[str, object]:
    args = ['observe']
    _extend_text_options(args, '--task', task_ids)
    _extend_text_options(args, '--ref', refs)
    _append_json_output_arg(args, json_lines=json_lines)
    return _project_structured_surface(
        _run_control_plane(args, json_lines=json_lines, json_output=not json_lines)
    )


@mcp.tool(name='control_plane_status')
def _control_plane_status(json_output: bool = True, include_text: bool = True) -> Dict[str, object]:
    if not json_output and not include_text:
        include_text = True
    text_result = _run_control_plane(['status']) if include_text else {}
    if not json_output:
        return text_result
    json_result = _run_control_plane(['status', '--json'], json_output=True)
    return _merge_status_surfaces(text_result, json_result)


@mcp.tool(name='control_plane_sync_state')
def _control_plane_sync_state(since_token: str = '') -> Dict[str, object]:
    args = ['sync-state']
    token = str(since_token or '').strip()
    if token:
        args.extend(['--since-token', token])
    return _project_structured_surface(_run_control_plane(args, json_output=True))


@mcp.tool(name='control_plane_pulse')
def _control_plane_pulse(
    silent: bool = True,
    phase: str = '',
    summary: str = '',
    next_step: str = '',
    blockers: Optional[List[str]] = None,
    owned_paths: Optional[List[str]] = None,
    evidence_refs: Optional[List[str]] = None,
) -> Dict[str, object]:
    args = ['pulse']
    if silent:
        args.append('--silent')
    _extend_text_options(args, '--phase', phase)
    _extend_text_options(args, '--summary', summary)
    _extend_text_options(args, '--next-step', next_step)
    _extend_text_options(args, '--blocker', blockers, dedupe=True)
    _extend_text_options(args, '--owned-path', owned_paths, dedupe=True)
    _extend_text_options(args, '--evidence-ref', evidence_refs, dedupe=True)
    pulse_result = _run_control_plane(args)
    if not bool(pulse_result.get('ok')):
        return pulse_result
    json_result = _run_control_plane(['status', '--json'], json_output=True)
    return _merge_status_surfaces(pulse_result, json_result)


@mcp.tool(name='control_plane_task_add')
def _control_plane_task_add(task_id: str, title: str, priority: int = 2) -> Dict[str, object]:
    args = ['task', 'add', task_id, title, '--priority', str(priority)]
    return _run_task_mutation(args, f'task creation for {task_id}', task_id)


@mcp.tool(name='control_plane_task_update')
def _control_plane_task_update(
    task_id: str,
    title: Optional[str] = None,
    priority: Optional[int] = None,
) -> Dict[str, object]:
    args = ['task', 'update', task_id]
    if title:
        args.extend(['--title', title])
    if priority is not None:
        args.extend(['--priority', str(priority)])
    return _run_task_mutation(args, f'task update for {task_id}', task_id)


@mcp.tool(name='control_plane_lease_acquire')
def _control_plane_lease_acquire(task_id: str, sync_files: bool = True) -> Dict[str, object]:
    args = ['lease-acquire', task_id]
    if sync_files:
        args.append('--sync-files')
    return _run_task_mutation(
        args,
        f'lease acquisition for task {task_id}',
        task_id,
        remediate=True,
        leased=False,
    )


@mcp.tool(name='control_plane_lease_release')
def _control_plane_lease_release(task_id: str, status: str = 'done') -> Dict[str, object]:
    args = ['lease-release', task_id, '--status', status]
    return _run_task_mutation(args, f'lease release for task {task_id}', task_id, remediate=True)


@mcp.tool(name='control_plane_note')
def _control_plane_note(
    task_id: str,
    message: str,
    kind: str = 'note',
    related_task_ids: Optional[List[str]] = None,
    refs: Optional[List[str]] = None,
) -> Dict[str, object]:
    args = ['note', message, '--task', task_id]
    _extend_text_options(args, '--kind', kind)
    _extend_text_options(args, '--related-task', related_task_ids)
    _extend_text_options(args, '--ref', refs)
    return _run_task_mutation(args, f'note recording for task {task_id}', task_id, remediate=True)


@mcp.tool(name='control_plane_commit_plan')
def _control_plane_commit_plan(json_lines: bool = False, json_tag: str = '') -> Dict[str, object]:
    args = _commit_args(plan=True, json_lines=json_lines, json_tag=json_tag)
    return _run_control_plane_mutation(
        args,
        json_lines=json_lines,
        json_output=not json_lines,
    )


@mcp.tool(name='control_plane_commit_execute')
def _control_plane_commit_execute(
    json_lines: bool = False, json_tag: str = ''
) -> Dict[str, object]:
    args = _commit_args(plan=False, json_lines=json_lines, json_tag=json_tag)
    return _run_preflighted_mutation(
        args,
        action_label='commit execution',
        json_lines=json_lines,
        json_output=not json_lines,
    )


@mcp.tool(name='control_plane_autopilot')
def _control_plane_autopilot(
    json_lines: bool = True, auto_commit: bool = False
) -> Dict[str, object]:
    args = ['autopilot']
    if auto_commit:
        args.append('--auto-commit')
    if json_lines:
        args.append('--json-lines')
    return _run_preflighted_mutation(
        args,
        action_label='autopilot startup',
        json_lines=json_lines,
    )


def _append_json_output_arg(args: List[str], *, json_lines: bool) -> None:
    args.append('--json-lines' if json_lines else '--json')


def _extend_text_options(
    args: List[str],
    option: str,
    values: object,
    *,
    dedupe: bool = False,
) -> None:
    tokens = collect_text_tokens(values) if dedupe else text_values(values)
    for token in tokens:
        args.extend([option, token])


def _run_task_mutation(
    args: List[str],
    action_label: str,
    task_id: str,
    *,
    remediate: bool = False,
    focus_result: bool = False,
    leased: Optional[bool] = None,
    require_peer_convergence: bool = True,
) -> Dict[str, object]:
    return _run_preflighted_mutation(
        args,
        action_label=action_label,
        payload_task_id=task_id,
        remediation_task_id=task_id if remediate else '',
        focus_result=focus_result,
        leased=leased,
        require_peer_convergence=require_peer_convergence,
    )


def _commit_args(*, plan: bool, json_lines: bool, json_tag: str) -> List[str]:
    args = ['commit']
    if plan:
        args.append('--plan')
    _append_json_output_arg(args, json_lines=json_lines)
    if json_tag:
        args.extend(['--json-tag', json_tag])
    return args


def _run_control_plane(
    args: List[str],
    json_lines: bool = False,
    json_output: bool = False,
    extra_env: Optional[dict] = None,
) -> Dict[str, object]:
    blocked = _server_checkout_drift_block(args)
    if blocked is not None:
        return blocked
    command = build_control_plane_cli_command(*args, python_executable=sys.executable)
    result = run_command(
        command,
        cwd=REPO_PATHS.root,
        stdin=subprocess.DEVNULL,
        env=ensure_env(extra_env),
        capture_output=True,
    )
    stdout = command_stdout(result).strip()
    stderr = command_stderr(result).strip()
    exit_code = command_exit_code(result)
    ok = command_ok(result)
    payload: object = stdout
    if json_lines:
        payload = _json_loads_lines(stdout)
    elif json_output:
        try:
            payload = json.loads(stdout) if stdout else {}
        except json.JSONDecodeError:
            payload = {'raw': stdout}
    _record_tool_invocation(
        _event_tool_name(args),
        ok=ok,
        payload={
            'exit_code': exit_code,
            'command': command,
        },
    )
    return {
        'ok': ok,
        'exit_code': exit_code,
        'command': command,
        'stdout': payload,
        'stderr': stderr,
    }


def _run_control_plane_mutation(
    args: List[str],
    json_lines: bool = False,
    json_output: bool = False,
    extra_env: Optional[dict] = None,
) -> Dict[str, object]:
    result = _run_control_plane(
        args,
        json_lines=json_lines,
        json_output=json_output,
        extra_env=extra_env,
    )
    if not bool(result.get('ok')):
        return result
    return _attach_post_mutation_sync_state(result)


def _attach_post_mutation_sync_state(result: Dict[str, object]) -> Dict[str, object]:
    sync_result = _run_control_plane(['sync-state'], json_output=True)
    payload = _extract_structured_payload(sync_result.get('stdout'))
    attached = dict(result)
    attached['post_mutation_sync_command'] = sync_result.get('command')
    if not bool(sync_result.get('ok')) or not isinstance(payload, dict):
        attached['post_mutation_sync_failed'] = True
        attached['post_mutation_sync_error'] = _merge_status_messages(sync_result.get('stderr'))
        return attached
    sync_state = payload.get('sync_state')
    sync_state = sync_state if isinstance(sync_state, dict) else payload
    attached['sync_poll'] = payload
    attached['sync_state'] = sync_state
    apply_event_stream_poll_contract(attached)
    return attached


def _server_checkout_drift_block(args: List[str]) -> Optional[Dict[str, object]]:
    request_label = _server_request_label(args)
    payload = server_repo_paths_checkout_drift_payload(
        repo_paths=REPO_PATHS,
        boot_checkout=_SERVER_BOOT_CHECKOUT,
        action_label=request_label,
        server_name=APP_NAME,
    )
    if payload is None:
        return None
    return _project_structured_surface(
        {
            'ok': False,
            'exit_code': SERVER_CONVERGENCE_EXIT_CODE,
            'command': build_control_plane_cli_command(*args, python_executable=sys.executable),
            'stdout': payload,
            'stderr': '',
        }
    )


def _server_request_label(args: List[str]) -> str:
    tokens = [str(token or '').strip() for token in args if str(token or '').strip()]
    return (
        'control-plane request `{}`'.format(' '.join(tokens)) if tokens else 'control-plane request'
    )


def _event_tool_name(args: List[str]) -> str:
    tokens = [str(token or '').strip() for token in args if str(token or '').strip()]
    return 'control_plane:{}'.format(' '.join(tokens)) if tokens else 'control_plane'


def _record_tool_invocation(
    tool: str,
    *,
    ok: bool,
    payload: Optional[Dict[str, object]] = None,
) -> None:
    append_mcp_tool_invocation_event(
        REPO_PATHS.root,
        server_name=APP_NAME,
        tool=tool,
        ok=ok,
        payload=payload,
    )


def _merge_status_surfaces(
    text_result: Dict[str, object],
    json_result: Dict[str, object],
) -> Dict[str, object]:
    result = dict(text_result or json_result)
    structured = _extract_structured_payload(json_result.get('stdout'))
    text_ok = bool((text_result or {}).get('ok')) if text_result else True
    json_ok = bool(json_result.get('ok'))
    result['ok'] = text_ok and json_ok
    if not result['ok']:
        result['exit_code'] = _coerce_exit_code(
            json_result.get('exit_code'),
            result.get('exit_code'),
        )
    merged_stderr = _merge_status_messages(
        (text_result or {}).get('stderr'),
        json_result.get('stderr'),
    )
    if merged_stderr:
        result['stderr'] = merged_stderr
    result['json'] = structured
    result['json_command'] = json_result.get('command')
    if structured is not None:
        for key in _STATUS_SURFACE_KEYS:
            result[key] = structured.get(key)
    apply_event_stream_poll_contract(result)
    return result


def _run_preflighted_mutation(
    args: List[str],
    *,
    action_label: str,
    payload_task_id: str = '',
    remediation_task_id: str = '',
    focus_result: bool = False,
    leased: Optional[bool] = None,
    require_peer_convergence: bool = True,
    json_lines: bool = False,
    json_output: bool = False,
) -> Dict[str, object]:
    blocked = _mutation_preflight_block(
        args=args,
        action_label=action_label,
        payload_task_id=payload_task_id,
        remediation_task_id=remediation_task_id,
        focus_result=focus_result,
        leased=leased,
        require_peer_convergence=require_peer_convergence,
    )
    if blocked is not None:
        return blocked
    return _run_control_plane_mutation(args, json_lines=json_lines, json_output=json_output)


def _mutation_preflight_block(
    *,
    args: List[str],
    action_label: str,
    payload_task_id: str = '',
    remediation_task_id: str = '',
    focus_result: bool = False,
    leased: Optional[bool] = None,
    require_peer_convergence: bool = True,
) -> Optional[Dict[str, object]]:
    status_result = _run_control_plane(['status', '--json'], json_output=True)
    payload = mutation_preflight_payload(
        status_result=status_result,
        action_label=action_label,
        payload_task_id=payload_task_id,
        remediation_task_id=remediation_task_id,
        focus_result=focus_result,
        leased=leased,
        require_peer_convergence=require_peer_convergence,
    )
    if not bool(payload.get('blocked')):
        return None
    return _project_structured_surface(
        {
            'ok': False,
            'exit_code': _MUTATION_PREFLIGHT_EXIT_CODE,
            'command': build_control_plane_cli_command(*args, python_executable=sys.executable),
            'preflight_command': status_result.get('command'),
            'stdout': payload,
            'stderr': _merge_status_messages(status_result.get('stderr')),
        }
    )


def _project_structured_surface(result: Dict[str, object]) -> Dict[str, object]:
    structured = _extract_structured_payload(result.get('stdout'))
    if not isinstance(structured, dict):
        return result
    projected = dict(result)
    projected['json'] = structured
    for key in _STRUCTURED_SURFACE_KEYS:
        if key in structured:
            projected[key] = structured.get(key)
    apply_event_stream_poll_contract(projected)
    return projected


def _merge_status_messages(*values: object) -> str:
    items = []
    seen = set()
    for value in values:
        token = str(value or '').strip()
        if not token or token in seen:
            continue
        items.append(token)
        seen.add(token)
    return '\n'.join(items)


def _coerce_exit_code(*values: object) -> int:
    for value in values:
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.strip():
            try:
                return int(value)
            except ValueError:
                continue
    return 1


def _extract_structured_payload(payload: object) -> Optional[Dict[str, object]]:
    if isinstance(payload, dict):
        return {str(key): value for key, value in payload.items()}
    if not isinstance(payload, list):
        return None
    for item in reversed(payload):
        if isinstance(item, dict):
            return {str(key): value for key, value in item.items()}
    return None


def _json_loads_lines(payload: str) -> List[object]:
    results: List[object] = []
    for line in payload.splitlines():
        if not line.strip():
            continue
        try:
            results.append(json.loads(line))
        except json.JSONDecodeError:
            results.append({'raw': line})
    return results


def _activate_repo_paths(repo_paths: RepoPaths) -> None:
    global REPO_PATHS  # noqa: PLW0603
    global _SERVER_BOOT_CHECKOUT  # noqa: PLW0603
    REPO_PATHS = repo_paths
    _SERVER_BOOT_CHECKOUT = activate_server_checkout(REPO_PATHS, server_name=APP_NAME)


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS = build_repo_paths()  # type: RepoPaths
_SERVER_BOOT_CHECKOUT = {}  # type: Dict[str, str]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_cli_mcp_server_entrypoint(
        app,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
    )


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
