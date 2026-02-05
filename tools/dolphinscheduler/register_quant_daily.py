"""Register the quant daily pipeline as a DolphinScheduler process definition."""

import json
import os
from pathlib import Path
from typing import Dict
from typing import Optional
from urllib import parse
from urllib import request

from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from examples.data_platform.quant_daily_e2e import build_quant_daily_pipeline


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value:
        return value
    return default


def _post_form(
    url: str,
    payload: Dict[str, object],
    headers: Optional[Dict[str, str]] = None,
) -> Dict[str, object]:
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {})
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    return json.loads(body)


def _request_json(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    *,
    method: Optional[str] = None,
) -> Dict[str, object]:
    req = request.Request(url, headers=headers or {}, method=method)
    with request.urlopen(req, timeout=10) as resp:
        body = resp.read().decode('utf-8')
    return json.loads(body)


def _session_headers(session_id: str) -> Dict[str, str]:
    return {'sessionId': session_id}


def _login(base_url: str, username: str, password: str) -> str:
    payload = {'userName': username, 'userPassword': password}
    response = _post_form(f'{base_url}/login', payload)
    data = response.get('data') if isinstance(response.get('data'), dict) else {}
    session_id = data.get('sessionId')
    if not session_id:
        raise RuntimeError('login failed: {}'.format(response))
    return str(session_id)


def _ensure_project(base_url: str, session_id: str, name: str, description: str) -> int:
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
        raise RuntimeError('project create failed: {}'.format(created))
    return int(code)


def _find_process_definition(base_url: str, session_id: str, project_code: int, name: str) -> Optional[int]:
    headers = _session_headers(session_id)
    query = parse.urlencode({'name': name})
    response = _request_json(
        f'{base_url}/projects/{project_code}/process-definition/query-by-name?{query}',
        headers=headers,
    )
    data = response.get('data')
    if isinstance(data, dict) and data.get('code'):
        return int(data.get('code'))
    return None


def _get_user_info(base_url: str, session_id: str) -> Dict[str, object]:
    headers = _session_headers(session_id)
    response = _request_json(f'{base_url}/users/get-user-info', headers=headers)
    data = response.get('data')
    if isinstance(data, dict):
        return data
    raise RuntimeError('fetch user info failed: {}'.format(response))


def _normalize_task_definitions(
    definition: Dict[str, object],
    *,
    project_code: int,
    user_id: int,
) -> None:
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
    query = parse.urlencode(params)
    if code is None:
        response = _post_form(
            f'{base_url}/projects/{project_code}/process-definition',
            params,
            headers=headers,
        )
        data = response.get('data') if isinstance(response.get('data'), dict) else {}
        created_code = data.get('code')
        if not created_code:
            raise RuntimeError('process definition create failed: {}'.format(response))
        return int(created_code)
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}',
        params,
        headers=headers,
    )
    if response.get('code') != 0:
        raise RuntimeError('process definition update failed: {}'.format(response))
    return code


def _release_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    code: int,
    name: str,
) -> None:
    headers = _session_headers(session_id)
    query = parse.urlencode({'releaseState': 'ONLINE', 'name': name})
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}/release',
        {'releaseState': 'ONLINE', 'name': name},
        headers=headers,
    )
    if response.get('code') != 0:
        raise RuntimeError('release failed: {}'.format(response))


def main() -> int:
    base_url = (_env('DOLPHINSCHEDULER_BASE_URL', 'http://localhost:12345/dolphinscheduler') or '').rstrip('/')
    username = _env('DOLPHINSCHEDULER_USER', 'admin') or 'admin'
    password = _env('DOLPHINSCHEDULER_PASSWORD', 'DI_Effect_666!') or 'DI_Effect_666!'
    project_name = _env('DOLPHINSCHEDULER_PROJECT', 'di_effect_demo') or 'di_effect_demo'
    project_desc = _env('DOLPHINSCHEDULER_PROJECT_DESC', 'di-effect demo') or 'di-effect demo'
    trade_date = _env('DI_EFFECT_E2E_TRADE_DATE', '2026-01-02') or '2026-01-02'

    session_id = _login(base_url, username, password)
    project_code = _ensure_project(base_url, session_id, project_name, project_desc)
    user_info = _get_user_info(base_url, session_id)
    user_id = int(user_info.get('id', 1))

    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )
    adapter = DolphinSchedulerAdapter()
    definition = adapter.export(spec, export_format='definition')
    _normalize_task_definitions(definition, project_code=project_code, user_id=user_id)

    existing_code = _find_process_definition(base_url, session_id, project_code, spec.name)
    code = _create_or_update_definition(base_url, session_id, project_code, definition, code=existing_code)
    _release_definition(base_url, session_id, project_code, code, spec.name)

    print('DolphinScheduler definition ready:', {'project_code': project_code, 'process_code': code})
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

