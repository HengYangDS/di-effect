"""Register the quant daily pipeline as a DolphinScheduler process definition."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Optional
from urllib import parse
from urllib import request

from di_effect_cli.output import emit_line
from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.env import require_env
from scripts._shared._bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
PROCESS_DEFINITION_EXISTS_CODE = 10168
PROCESS_DEFINITION_RELEASED_CODE = 50008

# ============================================================================
# Helpers
# ============================================================================


def _post_form(
    url: str,
    payload: Dict[str, object],
    headers: Optional[Dict[str, str]] = None,
    *,
    method: str = 'POST',
) -> Dict[str, object]:
    """Return post form.

    Args:
        url (str): Endpoint URL.
        payload (Dict[str, object]): Form payload.
        headers (Optional[Dict[str, str]]): Optional headers.
        method (str): HTTP method.

    Returns:
        Dict[str, object]: Parsed JSON response.
    """
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {}, method=method)
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    return json.loads(body)


def _request_json(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    *,
    method: Optional[str] = None,
) -> Dict[str, object]:
    """Return request JSON.

    Args:
        url (str): Endpoint URL.
        headers (Optional[Dict[str, str]]): Optional headers.
        method (Optional[str]): HTTP method override.

    Returns:
        Dict[str, object]: Parsed JSON response.
    """
    req = request.Request(url, headers=headers or {}, method=method)
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    return json.loads(body)


def _session_headers(session_id: str) -> Dict[str, str]:
    """Return session headers.

    Args:
        session_id (str): Session id.

    Returns:
        Dict[str, str]: Session headers mapping.
    """
    return {'sessionId': session_id}


def _login(base_url: str, username: str, password: str) -> str:
    """Return login.

    Args:
        base_url (str): DolphinScheduler base URL.
        username (str): Username.
        password (str): Password.

    Returns:
        str: Session id.

    Raises:
        RuntimeError: If login fails.
    """
    payload = {'userName': username, 'userPassword': password}
    response = _post_form(f'{base_url}/login', payload)
    data = response.get('data') if isinstance(response.get('data'), dict) else {}
    session_id = data.get('sessionId')
    if not session_id:
        message = f'login failed: {response}'
        raise RuntimeError(message)
    return str(session_id)


def _ensure_project(base_url: str, session_id: str, name: str, description: str) -> int:
    """Ensure project.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        name (str): Project name.
        description (str): Project description.

    Returns:
        int: Project code.

    Raises:
        RuntimeError: If project creation fails.
    """
    headers = _session_headers(session_id)
    projects = _request_json(f'{base_url}/projects/list', headers=headers)
    items = projects.get('data') or []
    for item in items:
        if item.get('name') == name:
            return int(item.get('code'))
    query = parse.urlencode({'projectName': name, 'description': description})
    created = _request_json(f'{base_url}/projects?{query}', headers=headers, method='POST')
    data = created.get('data') if isinstance(created.get('data'), dict) else {}
    code = data.get('code')
    if not code:
        message = f'project create failed: {created}'
        raise RuntimeError(message)
    return int(code)


def _find_process_definition(
    base_url: str, session_id: str, project_code: int, name: str
) -> Optional[int]:
    """Find process definition.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        project_code (int): Project code.
        name (str): Process definition name.

    Returns:
        Optional[int]: Process definition code if found.
    """
    headers = _session_headers(session_id)
    query = parse.urlencode({'name': name})
    response = _request_json(
        f'{base_url}/projects/{project_code}/process-definition/query-by-name?{query}',
        headers=headers,
    )
    data = response.get('data')
    if isinstance(data, dict) and data.get('code'):
        return int(data.get('code'))
    # fallback to listing
    query = parse.urlencode({'pageNo': 1, 'pageSize': 200})
    response = _request_json(
        f'{base_url}/projects/{project_code}/process-definition?{query}',
        headers=headers,
    )
    payload = response.get('data') if isinstance(response.get('data'), dict) else {}
    items = payload.get('totalList') if isinstance(payload, dict) else None
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and item.get('name') == name and item.get('code'):
                return int(item.get('code'))
    return None


def _get_user_info(base_url: str, session_id: str) -> Dict[str, object]:
    """Return user info.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.

    Returns:
        Dict[str, object]: User info payload.

    Raises:
        RuntimeError: If user info retrieval fails.
    """
    headers = _session_headers(session_id)
    response = _request_json(f'{base_url}/users/get-user-info', headers=headers)
    data = response.get('data')
    if isinstance(data, dict):
        return data
    message = f'fetch user info failed: {response}'
    raise RuntimeError(message)


def _fetch_start_params(base_url: str) -> Optional[list]:
    """Fetch start params.

    Args:
        base_url (str): DolphinScheduler base URL.

    Returns:
        Optional[list]: Parameter spec list when available.
    """
    try:
        spec = _request_json(f'{base_url}/v3/api-docs/v1')
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    paths = spec.get('paths')
    if not isinstance(paths, dict):
        return None
    for path, payload in paths.items():
        if not isinstance(path, str) or not path.endswith('start-process-instance'):
            continue
        post = payload.get('post') if isinstance(payload, dict) else None
        params = post.get('parameters') if isinstance(post, dict) else None
        return list(params) if isinstance(params, list) else None
    return None


def _default_param_value(param: Dict[str, object]) -> object:
    """Return default param value.

    Args:
        param (Dict[str, object]): Parameter schema.

    Returns:
        object: Default parameter value.
    """
    schema = param.get('schema') if isinstance(param.get('schema'), dict) else {}
    if isinstance(schema, dict) and 'default' in schema:
        return schema['default']
    enum = schema.get('enum') if isinstance(schema, dict) else None
    if isinstance(enum, list) and enum:
        return enum[0]
    ptype = schema.get('type') if isinstance(schema, dict) else None
    if ptype in ('integer', 'number'):
        return 0
    if ptype == 'boolean':
        return False
    return ''


def _build_start_payload(process_code: int, params: Optional[list]) -> Dict[str, object]:
    """Build start payload.

    Args:
        process_code (int): Process definition code.
        params (Optional[list]): Parameter definitions.

    Returns:
        Dict[str, object]: Start payload mapping.
    """
    payload: Dict[str, object] = {}
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    if not params:
        payload['processDefinitionCode'] = process_code
        payload['failureStrategy'] = 'CONTINUE'
        payload['warningType'] = 'NONE'
        payload['warningGroupId'] = 0
        payload['workerGroup'] = 'default'
        payload['environmentCode'] = -1
        return payload
    for param in params:
        if not isinstance(param, dict):
            continue
        name = param.get('name')
        if not name:
            continue
        required = bool(param.get('required'))
        if not required and name not in ('processDefinitionCode',):
            continue
        if name in ('processDefinitionCode', 'processDefineCode', 'processDefinitionId'):
            payload[name] = process_code
            continue
        if name in ('scheduleTime', 'startTime', 'startTimeParam'):
            payload[name] = now
            continue
        if name in ('warningGroupId', 'warning_group_id'):
            payload[name] = 0
            continue
        if name in ('workerGroup', 'worker_group'):
            payload[name] = 'default'
            continue
        payload[name] = _default_param_value(param)
    return payload


def _start_process_instance(
    base_url: str,
    session_id: str,
    project_code: int,
    process_code: int,
) -> Dict[str, object]:
    """Start process instance.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        project_code (int): Project code.
        process_code (int): Process definition code.

    Returns:
        Dict[str, object]: Start process response.

    Raises:
        RuntimeError: If the start request fails.
    """
    headers = _session_headers(session_id)
    params = _fetch_start_params(base_url)
    payload = _build_start_payload(process_code, params)
    response = _post_form(
        f'{base_url}/projects/{project_code}/executors/start-process-instance',
        payload,
        headers=headers,
    )
    if response.get('code') != 0:
        detail = {'response': response, 'payload': payload, 'params': params}
        message = f'start process instance failed: {detail}'
        raise RuntimeError(message)
    return response


def _normalize_task_definitions(
    definition: Dict[str, object],
    *,
    project_code: int,
    user_id: int,
) -> None:
    """Normalize task definitions.

    Args:
        definition (Dict[str, object]): Process definition payload.
        project_code (int): Project code.
        user_id (int): User id.
    """
    raw_tasks = json.loads(definition['taskDefinitionJson'])
    for task in raw_tasks:
        task.setdefault('projectCode', project_code)
        task.setdefault('userId', user_id)
        task.setdefault('flag', 'YES')
        task.setdefault('isCache', 'NO')
        task.setdefault('taskPriority', 'MEDIUM')
        task.setdefault('workerGroup', 'default')
        task.setdefault('failRetryTimes', int(task.get('failRetryTimes', 0)))
        task.setdefault('failRetryInterval', int(task.get('failRetryInterval', 1)))
        task.setdefault('timeoutFlag', 'OPEN' if task.get('timeout') else 'CLOSE')
        task.setdefault('timeoutNotifyStrategy', 'WARN')
        task.setdefault('timeout', int(task.get('timeout', 0) or 0))
        task.setdefault('delayTime', int(task.get('delayTime', 0) or 0))
        task.setdefault('resourceIds', '')
        task.setdefault('taskGroupId', int(task.get('taskGroupId', 0) or 0))
        task.setdefault('taskGroupPriority', int(task.get('taskGroupPriority', 0) or 0))
        task.setdefault('cpuQuota', int(task.get('cpuQuota', -1) or -1))
        task.setdefault('memoryMax', int(task.get('memoryMax', -1) or -1))
        task.setdefault('environmentCode', int(task.get('environmentCode', 0) or 0))
        task.setdefault('taskExecuteType', task.get('taskExecuteType') or 'BATCH')
    definition['taskDefinitionJson'] = json.dumps(raw_tasks, separators=(',', ':'))


def _create_or_update_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    definition: Dict[str, object],
    *,
    code: Optional[int],
) -> int:
    """Create or update definition.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        project_code (int): Project code.
        definition (Dict[str, object]): Process definition payload.
        code (Optional[int]): Existing process code.

    Returns:
        int: Process definition code.

    Raises:
        RuntimeError: If create or update fails.
    """
    headers = _session_headers(session_id)
    params = {
        'name': definition['name'],
        'description': definition.get('description', ''),
        'globalParams': definition['globalParams'],
        'locations': definition['locations'],
        'timeout': definition['timeout'],
        'taskRelationJson': definition['taskRelationJson'],
        'taskDefinitionJson': definition['taskDefinitionJson'],
        'executionType': definition.get('executionType', 'PARALLEL'),
    }
    if code is None:
        response = _post_form(
            f'{base_url}/projects/{project_code}/process-definition',
            params,
            headers=headers,
        )
        data = response.get('data') if isinstance(response.get('data'), dict) else {}
        created_code = data.get('code')
        if not created_code:
            if response.get('code') == PROCESS_DEFINITION_EXISTS_CODE:
                existing = _find_process_definition(
                    base_url, session_id, project_code, definition['name']
                )
                if existing:
                    code = existing
                else:
                    message = f'process definition name exists but lookup failed: {response}'
                    raise RuntimeError(message)
            else:
                message = f'process definition create failed: {response}'
                raise RuntimeError(message)
        if created_code:
            return int(created_code)
        return _create_or_update_definition(
            base_url,
            session_id,
            project_code,
            definition,
            code=code,
        )
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}',
        params,
        headers=headers,
        method='PUT',
    )
    if response.get('code') != 0:
        if response.get('code') == PROCESS_DEFINITION_RELEASED_CODE:
            _set_release_state(
                base_url,
                session_id,
                project_code,
                code,
                definition['name'],
                'OFFLINE',
            )
            response = _post_form(
                f'{base_url}/projects/{project_code}/process-definition/{code}',
                params,
                headers=headers,
                method='PUT',
            )
            if response.get('code') != 0:
                message = f'process definition update failed: {response}'
                raise RuntimeError(message)
        else:
            message = f'process definition update failed: {response}'
            raise RuntimeError(message)
    return code


def _set_release_state(
    base_url: str,
    session_id: str,
    project_code: int,
    code: int,
    name: str,
    state: str,
) -> None:
    """Build set release state.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        project_code (int): Project code.
        code (int): Process definition code.
        name (str): Process definition name.
        state (str): Release state.

    Raises:
        RuntimeError: If release update fails.
    """
    headers = _session_headers(session_id)
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}/release',
        {'releaseState': state, 'name': name},
        headers=headers,
    )
    if response.get('code') != 0:
        message = f'release failed: {response}'
        raise RuntimeError(message)


def _release_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    code: int,
    name: str,
) -> None:
    """Return release definition.

    Args:
        base_url (str): DolphinScheduler base URL.
        session_id (str): Session id.
        project_code (int): Project code.
        code (int): Process definition code.
        name (str): Process definition name.
    """
    _set_release_state(base_url, session_id, project_code, code, name, 'ONLINE')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Register the quant daily workflow in DolphinScheduler.

    Returns:
        int: Exit code.
    """
    bootstrap_repo_paths(Path(__file__))
    from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_pipeline

    base_url = require_env('DOLPHINSCHEDULER_BASE_URL').rstrip('/')
    username = require_env('DOLPHINSCHEDULER_USER')
    password = require_env('DOLPHINSCHEDULER_PASSWORD')
    project_name = get_env('DOLPHINSCHEDULER_PROJECT', default='di_effect_demo')
    project_desc = get_env('DOLPHINSCHEDULER_PROJECT_DESC', default='di-effect demo')
    trade_date = get_env('DI_EFFECT_E2E_TRADE_DATE', default='2026-01-02')

    session_id = _login(base_url, username, password)
    project_code = _ensure_project(base_url, session_id, project_name, project_desc)
    user_info = _get_user_info(base_url, session_id)
    user_id = int(user_info.get('id', 1))

    spec = _build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )
    adapter = DolphinSchedulerAdapter()
    definition = adapter.export(spec, export_format='definition')
    _normalize_task_definitions(definition, project_code=project_code, user_id=user_id)

    existing_code = _find_process_definition(base_url, session_id, project_code, spec.name)
    code = _create_or_update_definition(
        base_url, session_id, project_code, definition, code=existing_code
    )
    _release_definition(base_url, session_id, project_code, code, spec.name)

    start_enabled = get_env_bool('DOLPHINSCHEDULER_AUTO_START', default=True)
    if start_enabled:
        start_resp = _start_process_instance(base_url, session_id, project_code, code)
    else:
        start_resp = None

    emit_line(
        'DolphinScheduler definition ready:',
        {'project_code': project_code, 'process_code': code, 'start': start_resp},
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
