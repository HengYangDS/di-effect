"""DolphinScheduler control-plane client for compiled definition projections.

Responsibility: publish compiled DolphinScheduler definitions through the REST control plane.
Usage: import from tool entrypoints after exporting a definition via ``DolphinSchedulerAdapter``.
Boundary: control-plane HTTP only; does not compile specs or construct provider definitions.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from urllib import error
from urllib import parse
from urllib import request

from typing_extensions import Protocol

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_document

# ============================================================================
# Types and Constants
# ============================================================================

_PROCESS_DEFINITION_EXISTS_CODE = 10168
_PROCESS_DEFINITION_RELEASED_CODE = 50008

# ============================================================================
# Public API
# ============================================================================


@attrs.define(slots=True)
class DolphinSchedulerControlClient:
    """Publish compiled DolphinScheduler definitions through the REST API."""

    base_url: str
    username: str
    password: str

    def __attrs_post_init__(self) -> None:
        """Normalize connection credentials."""
        object.__setattr__(
            self,
            'base_url',
            normalize_non_empty_str(self.base_url, field='base_url').rstrip('/'),
        )
        object.__setattr__(
            self,
            'username',
            normalize_non_empty_str(self.username, field='username'),
        )
        if self.password is None:
            raise ValueError('password is required')
        object.__setattr__(self, 'password', str(self.password))

    def register_definition(
        self,
        *,
        project_name: str,
        project_description: str,
        definition: Mapping[str, object],
        process_name: str,
        auto_start: bool = True,
    ) -> Dict[str, object]:
        """Register, release, and optionally start one compiled process definition."""
        normalized_process_name = normalize_non_empty_str(process_name, field='process_name')
        session_id = _login(self.base_url, self.username, self.password)
        project_code = _ensure_project(
            self.base_url,
            session_id,
            normalize_non_empty_str(project_name, field='project_name'),
            project_description,
        )
        user_info = _get_user_info(self.base_url, session_id)
        user_id = int_token(user_info.get('id'), default=1)
        normalized_definition = normalize_definition_task_defaults(
            definition,
            project_code=project_code,
            user_id=user_id,
        )
        existing_code = _find_process_definition(
            self.base_url,
            session_id,
            project_code,
            normalized_process_name,
        )
        code = _create_or_update_definition(
            self.base_url,
            session_id,
            project_code,
            normalized_definition,
            code=existing_code,
        )
        _release_definition(
            self.base_url,
            session_id,
            project_code,
            code,
            normalized_process_name,
        )
        start_response = None
        if auto_start:
            start_response = _start_process_instance(
                self.base_url,
                session_id,
                project_code,
                code,
            )
        return {
            'definition_name': normalized_process_name,
            'project_code': project_code,
            'process_code': code,
            'start': start_response,
        }


def normalize_definition_task_defaults(
    definition: Mapping[str, object],
    *,
    project_code: int,
    user_id: int,
) -> Dict[str, object]:
    """Return one DolphinScheduler definition with normalized task runtime defaults."""
    normalized_definition = mapping_payload(definition)
    raw_tasks = parse_json_document(str(normalized_definition.get('taskDefinitionJson') or '[]'))
    if not isinstance(raw_tasks, list):
        raise TypeError('taskDefinitionJson must decode to a JSON array')

    normalized_tasks = []
    for raw_task in raw_tasks:
        if not isinstance(raw_task, dict):
            raise TypeError('taskDefinitionJson entries must decode to JSON objects')
        task = mapping_payload(raw_task)
        task.setdefault('projectCode', project_code)
        task.setdefault('userId', user_id)
        task.setdefault('flag', 'YES')
        task.setdefault('isCache', 'NO')
        task.setdefault('taskPriority', 'MEDIUM')
        task.setdefault('workerGroup', 'default')
        task.setdefault('failRetryTimes', int_token(task.get('failRetryTimes')))
        task.setdefault('failRetryInterval', int_token(task.get('failRetryInterval'), default=1))
        task.setdefault('timeoutFlag', 'OPEN' if task.get('timeout') else 'CLOSE')
        task.setdefault('timeoutNotifyStrategy', 'WARN')
        task.setdefault('timeout', int_token(task.get('timeout')))
        task.setdefault('delayTime', int_token(task.get('delayTime')))
        task.setdefault('resourceIds', '')
        task.setdefault('taskGroupId', int_token(task.get('taskGroupId')))
        task.setdefault('taskGroupPriority', int_token(task.get('taskGroupPriority')))
        task.setdefault('cpuQuota', int_token(task.get('cpuQuota'), default=-1))
        task.setdefault('memoryMax', int_token(task.get('memoryMax'), default=-1))
        task.setdefault('environmentCode', int_token(task.get('environmentCode')))
        task.setdefault('taskExecuteType', task.get('taskExecuteType') or 'BATCH')
        normalized_tasks.append(task)

    normalized_definition['taskDefinitionJson'] = json.dumps(
        normalized_tasks,
        separators=(',', ':'),
    )
    return normalized_definition


# ============================================================================
# Private Helpers
# ============================================================================


class _ReadableResponse(Protocol):
    """Minimal urllib response body protocol."""

    def read(self) -> object:
        """Return one response body."""


def _response_text(response: _ReadableResponse) -> str:
    """Return decoded response text from one urllib response-like object."""
    body = response.read()
    if isinstance(body, bytes):
        return body.decode('utf-8')
    return str(body)


def _parse_json_response(text: str) -> Dict[str, object]:
    """Return a mapping-shaped JSON payload from one response body."""
    try:
        payload = parse_json_document(text)
    except ValueError:
        return {'raw': text}
    if isinstance(payload, MappingABC):
        return mapping_payload(payload)
    return {'data': payload}


def _post_form(
    url: str,
    payload: Dict[str, object],
    headers: Optional[Dict[str, str]] = None,
    *,
    method: str = 'POST',
) -> Dict[str, object]:
    """Return one JSON mapping from a form-encoded POST or PUT request."""
    data = parse.urlencode(payload).encode('utf-8')
    req = request.Request(url, data=data, headers=headers or {}, method=method)  # noqa: S310
    try:
        with request.urlopen(req, timeout=10) as response:  # noqa: S310
            return _parse_json_response(_response_text(response))
    except error.HTTPError as exc:
        payload = _parse_json_response(_response_text(exc))
        payload.setdefault('status', exc.code)
        return payload


def _request_json(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    *,
    method: Optional[str] = None,
) -> Dict[str, object]:
    """Return one JSON mapping from a request without a form body."""
    req = request.Request(url, headers=headers or {}, method=method)  # noqa: S310
    try:
        with request.urlopen(req, timeout=10) as response:  # noqa: S310
            return _parse_json_response(_response_text(response))
    except error.HTTPError as exc:
        payload = _parse_json_response(_response_text(exc))
        payload.setdefault('status', exc.code)
        return payload


def _session_headers(session_id: str) -> Dict[str, str]:
    """Return authenticated session headers."""
    return {'sessionId': session_id}


def _login(base_url: str, username: str, password: str) -> str:
    """Return one DolphinScheduler session id."""
    response = _post_form(
        f'{base_url}/login',
        {'userName': username, 'userPassword': password},
    )
    data = mapping_payload(response.get('data'))
    session_id = data.get('sessionId')
    if not session_id:
        msg = f'login failed: {response}'
        raise RuntimeError(msg)
    return str(session_id)


def _ensure_project(base_url: str, session_id: str, name: str, description: str) -> int:
    """Return one existing or newly created project code."""
    headers = _session_headers(session_id)
    projects = _request_json(f'{base_url}/projects/list', headers=headers)
    for item in mapping_list(projects.get('data')):
        if item.get('name') == name:
            code = int_token(item.get('code'))
            if code:
                return code

    query = parse.urlencode({'projectName': name, 'description': description})
    created = _request_json(
        f'{base_url}/projects?{query}',
        headers=headers,
        method='POST',
    )
    data = mapping_payload(created.get('data'))
    code = int_token(data.get('code'))
    if not code:
        msg = f'project create failed: {created}'
        raise RuntimeError(msg)
    return code


def _find_process_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    name: str,
) -> Optional[int]:
    """Return the code for one named process definition when present."""
    headers = _session_headers(session_id)
    query = parse.urlencode({'name': name})
    response = _request_json(
        f'{base_url}/projects/{project_code}/process-definition/query-by-name?{query}',
        headers=headers,
    )
    data = mapping_payload(response.get('data'))
    code = int_token(data.get('code'))
    if code:
        return code

    response = _request_json(
        f'{base_url}/projects/{project_code}/process-definition?'
        f'{parse.urlencode({"pageNo": 1, "pageSize": 200})}',
        headers=headers,
    )
    payload = mapping_payload(response.get('data'))
    for item in mapping_list(payload.get('totalList')):
        code = int_token(item.get('code'))
        if item.get('name') == name and code:
            return code
    return None


def _get_user_info(base_url: str, session_id: str) -> Dict[str, object]:
    """Return the current user payload."""
    headers = _session_headers(session_id)
    response = _request_json(f'{base_url}/users/get-user-info', headers=headers)
    data = mapping_payload(response.get('data'))
    if data:
        return data
    msg = f'fetch user info failed: {response}'
    raise RuntimeError(msg)


def _fetch_start_params(base_url: str) -> Optional[List[Dict[str, object]]]:
    """Return executor start parameter metadata when the OpenAPI surface is reachable."""
    try:
        spec = _request_json(f'{base_url}/v3/api-docs/v1')
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    paths = mapping_payload(spec.get('paths'))
    if not paths:
        return None
    for path, payload in paths.items():
        if not isinstance(path, str) or not path.endswith('start-process-instance'):
            continue
        post_payload = mapping_payload(mapping_payload(payload).get('post'))
        params = mapping_list(post_payload.get('parameters'))
        return params or None
    return None


def _default_param_value(param: Dict[str, object]) -> object:
    """Return a best-effort default value for one OpenAPI parameter."""
    schema = mapping_payload(param.get('schema'))
    if 'default' in schema:
        return schema['default']
    enum = schema.get('enum')
    if isinstance(enum, list) and enum:
        return enum[0]
    ptype = schema.get('type')
    if ptype in ('integer', 'number'):
        return 0
    if ptype == 'boolean':
        return False
    return ''


def _build_start_payload(
    process_code: int,
    params: Optional[List[Dict[str, object]]],
) -> Dict[str, object]:
    """Return one best-effort executor start payload."""
    payload: Dict[str, object] = {}
    if not params:
        payload['processDefinitionCode'] = process_code
        payload['failureStrategy'] = 'CONTINUE'
        payload['warningType'] = 'NONE'
        payload['warningGroupId'] = 0
        payload['workerGroup'] = 'default'
        payload['environmentCode'] = -1
        return payload

    for param in params:
        name = str(param.get('name') or '')
        if not name:
            continue
        required = bool(param.get('required'))
        if not required and name not in ('processDefinitionCode',):
            continue
        if name in ('processDefinitionCode', 'processDefineCode', 'processDefinitionId'):
            payload[name] = process_code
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
    """Start one released process definition."""
    response = _post_form(
        f'{base_url}/projects/{project_code}/executors/start-process-instance',
        _build_start_payload(process_code, _fetch_start_params(base_url)),
        headers=_session_headers(session_id),
    )
    if response.get('code') != 0:
        msg = f'start process instance failed: {response}'
        raise RuntimeError(msg)
    return response


def _create_or_update_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    definition: Mapping[str, object],
    *,
    code: Optional[int],
) -> int:
    """Create or update one process definition and return its code."""
    headers = _session_headers(session_id)
    definition_name = normalize_non_empty_str(definition.get('name'), field='definition.name')
    params: Dict[str, object] = {
        'name': definition_name,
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
        data = mapping_payload(response.get('data'))
        created_code = int_token(data.get('code'))
        if created_code:
            return created_code
        if response.get('code') != _PROCESS_DEFINITION_EXISTS_CODE:
            msg = f'process definition create failed: {response}'
            raise RuntimeError(msg)
        existing = _find_process_definition(base_url, session_id, project_code, definition_name)
        if existing is None:
            msg = f'process definition name exists but lookup failed: {response}'
            raise RuntimeError(msg)
        return _create_or_update_definition(
            base_url,
            session_id,
            project_code,
            definition,
            code=existing,
        )

    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}',
        params,
        headers=headers,
        method='PUT',
    )
    if response.get('code') == 0:
        return code
    if response.get('code') != _PROCESS_DEFINITION_RELEASED_CODE:
        msg = f'process definition update failed: {response}'
        raise RuntimeError(msg)

    _set_release_state(
        base_url,
        session_id,
        project_code,
        code,
        definition_name,
        'OFFLINE',
    )
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}',
        params,
        headers=headers,
        method='PUT',
    )
    if response.get('code') != 0:
        msg = f'process definition update failed: {response}'
        raise RuntimeError(msg)
    return code


def _set_release_state(
    base_url: str,
    session_id: str,
    project_code: int,
    code: int,
    name: str,
    state: str,
) -> None:
    """Set one process definition release state."""
    response = _post_form(
        f'{base_url}/projects/{project_code}/process-definition/{code}/release',
        {'releaseState': state, 'name': name},
        headers=_session_headers(session_id),
    )
    if response.get('code') != 0:
        msg = f'release failed: {response}'
        raise RuntimeError(msg)


def _release_definition(
    base_url: str,
    session_id: str,
    project_code: int,
    code: int,
    name: str,
) -> None:
    """Release one process definition online."""
    _set_release_state(base_url, session_id, project_code, code, name, 'ONLINE')
