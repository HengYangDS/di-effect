"""Work-tracking task adapters behind a provider-agnostic control-plane port.

Responsibility: Route work-item create/update/transition calls through one module.
Usage: Maintenance scripts should call this module instead of importing provider-specific APIs.
Boundary: Provides portable adapters for `gitlab`, `youtrack`, and `control_plane`.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from importlib import import_module
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import quote
from urllib.parse import urlencode
from urllib.request import Request
from urllib.request import urlopen

from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_TEXT_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.process.commands import decode_external_text
from di_effect_tooling.work_tracking.env_contract import GITLAB_PROJECT_ID_ENV
from di_effect_tooling.work_tracking.env_contract import GITLAB_TIMEOUT_DEFAULT
from di_effect_tooling.work_tracking.env_contract import GITLAB_TIMEOUT_ENV
from di_effect_tooling.work_tracking.env_contract import GITLAB_TOKEN_ENV
from di_effect_tooling.work_tracking.env_contract import GITLAB_URL_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PROJECT_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TIMEOUT_DEFAULT
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TIMEOUT_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TOKEN_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_URL_ENV
from di_effect_tooling.work_tracking.env_contract import is_generic_placeholder_value
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.task_description import build_task_description_state_fields
from di_effect_tooling.work_tracking.task_description import parse_task_description

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_work_item',
    'load_work_item_state',
    'operation_supported',
    'provider_capabilities',
    'resolve_task_provider',
    'state_supported',
    'transition_work_item',
    'update_work_item',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TASK_OPERATION_PROVIDERS = ('control_plane', 'gitlab', 'youtrack')
_TASK_STATE_PROVIDERS = ('control_plane', 'gitlab', 'youtrack')
_TASK_PROVIDER_FALLBACK = resolve_work_provider_name()

_GITLAB_PAGE_SIZE = 100
_GITLAB_MAX_PAGES = 10

_GITLAB_MANAGED_LABEL = 'di-effect-work-item'
_GITLAB_PROVIDER_LABEL = 'provider::gitlab'
_GITLAB_STATUS_PREFIX = 'status::'
_GITLAB_SCOPE_PREFIX = 'scope::'
_GITLAB_OWNER_PREFIX = 'owner::'
_GITLAB_RISK_PREFIX = 'risk::'
_GITLAB_TYPE_PREFIX = 'type::'
_GITLAB_PRIORITY_PREFIX = 'priority::'
_GITLAB_DONE_STATUSES = {'done', 'closed', 'resolved'}
_GITLAB_MARKER_RE = re.compile(r'di-effect-work-item:([A-Za-z0-9._:-]{1,128})')

_YOUTRACK_PAGE_SIZE = 100
_YOUTRACK_MAX_PAGES = 10

_YOUTRACK_MANAGED_TAG = 'di-effect-work-item'
_YOUTRACK_PROVIDER_TAG = 'provider-youtrack'
_YOUTRACK_STATUS_PREFIX = 'status-'
_YOUTRACK_SCOPE_PREFIX = 'scope-'
_YOUTRACK_OWNER_PREFIX = 'owner-'
_YOUTRACK_RISK_PREFIX = 'risk-'
_YOUTRACK_TYPE_PREFIX = 'type-'
_YOUTRACK_PRIORITY_PREFIX = 'priority-'
_YOUTRACK_TASK_ID_PREFIX = 'task-id-'
_YOUTRACK_MARKER_RE = re.compile(r'di-effect-work-item:([A-Za-z0-9._:-]{1,128})')
_STATE_ERROR_STATUS_RE = re.compile(r'status=(\d{3})')
_HTTP_STATUS_UNAUTHORIZED = 401
_HTTP_STATUS_FORBIDDEN = 403
_HTTP_STATUS_NOT_FOUND = 404
_HTTP_STATUS_SERVER_MIN = 500
_HTTP_STATUS_SERVER_MAX = 600

TaskState = Tuple[Dict[str, Dict], Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


def resolve_task_provider(provider: Optional[str] = None) -> str:
    """Resolve task-adapter provider with policy-backed fallback.

    Args:
        provider (Optional[str]): Explicit provider override.

    Returns:
        str: Canonical provider name.
    """
    token = str(provider or _TASK_PROVIDER_FALLBACK).strip().lower()
    return resolve_work_provider_name(token)


def state_supported(provider: Optional[str] = None) -> bool:
    """Return whether provider supports task state loading.

    Args:
        provider (Optional[str]): Input provider.

    Returns:
        bool: Computed result.
    """
    provider_name = resolve_task_provider(provider)
    return provider_name in _TASK_STATE_PROVIDERS


def operation_supported(provider: Optional[str] = None) -> bool:
    """Return whether provider supports create/update/transition operations.

    Args:
        provider (Optional[str]): Input provider.

    Returns:
        bool: Computed result.
    """
    provider_name = resolve_task_provider(provider)
    return provider_name in _TASK_OPERATION_PROVIDERS


def provider_capabilities(provider: Optional[str] = None) -> Dict[str, object]:
    """Return task-adapter capabilities for one provider.

    Args:
        provider (Optional[str]): Input provider.

    Returns:
        Dict[str, object]: Computed result.
    """
    provider_name = resolve_task_provider(provider)
    return {
        'provider': provider_name,
        'state_supported': provider_name in _TASK_STATE_PROVIDERS,
        'operation_supported': provider_name in _TASK_OPERATION_PROVIDERS,
        'supported_state_providers': list(_TASK_STATE_PROVIDERS),
        'supported_operation_providers': list(_TASK_OPERATION_PROVIDERS),
        'fallback_provider': _TASK_PROVIDER_FALLBACK,
    }


def load_work_item_state(
    provider: Optional[str] = None,
) -> TaskState:
    """Load existing work-item state for planning/dedupe.

    Args:
        provider (Optional[str]): Provider override.

    Returns:
        TaskState: Work-item mapping and adapter metadata.

    Raises:
        _unsupported_provider_error: Raised when the operation fails.
    """
    capabilities = provider_capabilities(provider)
    provider_name = str(capabilities['provider'])
    _require_supported_provider(
        provider_name,
        capability='state',
        allowed=_TASK_STATE_PROVIDERS,
    )
    if provider_name == 'control_plane':
        tasks, _ = _load_control_plane_state_impl()
        normalized = tasks if isinstance(tasks, dict) else {}
        return normalized, {
            'provider': provider_name,
            'state_source': 'control_plane-events',
            'capabilities': capabilities,
        }
    if provider_name == 'gitlab':
        tasks, metadata = _load_gitlab_state_impl()
        normalized = tasks if isinstance(tasks, dict) else {}
        gitlab_payload: Dict[str, object] = {
            'provider': provider_name,
            'state_source': 'gitlab-issues',
            'capabilities': capabilities,
        }
        if isinstance(metadata, dict):
            gitlab_payload.update(metadata)
        return normalized, gitlab_payload
    if provider_name == 'youtrack':
        tasks, metadata = _load_youtrack_state_impl()
        normalized = tasks if isinstance(tasks, dict) else {}
        youtrack_payload: Dict[str, object] = {
            'provider': provider_name,
            'state_source': 'youtrack-issues',
            'capabilities': capabilities,
        }
        if isinstance(metadata, dict):
            youtrack_payload.update(metadata)
        return normalized, youtrack_payload
    raise _unsupported_provider_error(
        provider_name,
        capability='state',
        allowed=_TASK_STATE_PROVIDERS,
    )


def create_work_item(
    payload: SimpleNamespace,
    *,
    provider: Optional[str] = None,
) -> int:
    """Create one work item through provider adapter.

    Args:
        payload (SimpleNamespace): Input payload.
        provider (Optional[str]): Input provider.

    Returns:
        int: Computed result.

    Raises:
        _unsupported_provider_error: Raised when the operation fails.
    """
    provider_name = resolve_task_provider(provider)
    _require_supported_provider(
        provider_name,
        capability='create',
        allowed=_TASK_OPERATION_PROVIDERS,
    )
    if provider_name == 'control_plane':
        return _run_task_add_impl(payload)
    if provider_name == 'gitlab':
        return _run_gitlab_task_add_impl(payload)
    if provider_name == 'youtrack':
        return _run_youtrack_task_add_impl(payload)
    raise _unsupported_provider_error(
        provider_name,
        capability='create',
        allowed=_TASK_OPERATION_PROVIDERS,
    )


def update_work_item(
    payload: SimpleNamespace,
    *,
    provider: Optional[str] = None,
) -> int:
    """Update one work item through provider adapter.

    Args:
        payload (SimpleNamespace): Input payload.
        provider (Optional[str]): Input provider.

    Returns:
        int: Computed result.

    Raises:
        _unsupported_provider_error: Raised when the operation fails.
    """
    provider_name = resolve_task_provider(provider)
    _require_supported_provider(
        provider_name,
        capability='update',
        allowed=_TASK_OPERATION_PROVIDERS,
    )
    if provider_name == 'control_plane':
        return _run_task_update_impl(payload)
    if provider_name == 'gitlab':
        return _run_gitlab_task_update_impl(payload)
    if provider_name == 'youtrack':
        return _run_youtrack_task_update_impl(payload)
    raise _unsupported_provider_error(
        provider_name,
        capability='update',
        allowed=_TASK_OPERATION_PROVIDERS,
    )


def transition_work_item(
    payload: SimpleNamespace,
    *,
    provider: Optional[str] = None,
) -> int:
    """Transition one work item through provider adapter.

    Args:
        payload (SimpleNamespace): Input payload.
        provider (Optional[str]): Input provider.

    Returns:
        int: Computed result.

    Raises:
        _unsupported_provider_error: Raised when the operation fails.
    """
    provider_name = resolve_task_provider(provider)
    _require_supported_provider(
        provider_name,
        capability='transition',
        allowed=_TASK_OPERATION_PROVIDERS,
    )
    if provider_name == 'control_plane':
        return _run_task_move_impl(payload)
    if provider_name == 'gitlab':
        return _run_gitlab_task_move_impl(payload)
    if provider_name == 'youtrack':
        return _run_youtrack_task_move_impl(payload)
    raise _unsupported_provider_error(
        provider_name,
        capability='transition',
        allowed=_TASK_OPERATION_PROVIDERS,
    )


# -- Adapter implementations --


def _load_control_plane_state_impl() -> TaskState:
    """Load local control-plane task state from events.

    Returns:
        TaskState: Task mapping and metadata derived from control-plane events.
    """
    load_events = cast(
        Callable[[], object],
        _resolve_callable(
            module_path='di_effect_cli.agents.state.events',
            callable_name='load_events',
        ),
    )
    build_state = cast(
        Callable[[object], TaskState],
        _resolve_callable(
            module_path='di_effect_cli.agents.state.tasks',
            callable_name='build_state',
        ),
    )
    return build_state(load_events())


def _run_task_add_impl(payload: SimpleNamespace) -> int:
    """Run local control-plane task add command.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    run_task_add = cast(
        Callable[[SimpleNamespace], int],
        _resolve_callable(
            module_path='di_effect_cli.agents.commands.tasks',
            callable_name='run_task_add',
        ),
    )
    return run_task_add(payload)


def _run_task_update_impl(payload: SimpleNamespace) -> int:
    """Run local control-plane task update command.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    run_task_update = cast(
        Callable[[SimpleNamespace], int],
        _resolve_callable(
            module_path='di_effect_cli.agents.commands.tasks',
            callable_name='run_task_update',
        ),
    )
    return run_task_update(payload)


def _run_task_move_impl(payload: SimpleNamespace) -> int:
    """Run local control-plane task transition command.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    run_move = cast(
        Callable[[SimpleNamespace], int],
        _resolve_callable(
            module_path='di_effect_cli.agents.commands.tasks',
            callable_name='run_move',
        ),
    )
    return run_move(payload)


# -- GitLab adapter --


def _load_gitlab_state_impl() -> Tuple[Dict[str, Dict], Dict[str, object]]:
    """Load GitLab-backed work-item state.

    Returns:
        Tuple[Dict[str, Dict], Dict[str, object]]: Computed result.
    """
    try:
        client = _make_gitlab_client()
        return client.load_task_state()
    except (ConfigError, RuntimeError) as exc:
        return {}, _state_error_metadata(exc, provider='gitlab')


def _run_gitlab_task_add_impl(payload: SimpleNamespace) -> int:
    """Run GitLab create/upsert operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_gitlab_client()
        return client.create_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


def _run_gitlab_task_update_impl(payload: SimpleNamespace) -> int:
    """Run GitLab update operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_gitlab_client()
        return client.update_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


def _run_gitlab_task_move_impl(payload: SimpleNamespace) -> int:
    """Run GitLab transition operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_gitlab_client()
        return client.transition_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


class _GitLabTaskClient:
    """Minimal GitLab issue adapter for task state and task mutations."""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        project_id: str,
        timeout_seconds: int,
    ) -> None:
        """Initialize the GitLab task adapter.

        Args:
            base_url (str): Base GitLab URL.
            token (str): GitLab access token.
            project_id (str): GitLab project identifier.
            timeout_seconds (int): HTTP timeout in seconds.
        """
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.project_id = project_id
        self.timeout_seconds = timeout_seconds

    def load_task_state(self) -> Tuple[Dict[str, Dict], Dict[str, object]]:
        """Load managed task state from GitLab.

        Returns:
            Tuple[Dict[str, Dict], Dict[str, object]]: Computed result.
        """
        issues = self._list_managed_issues(include_closed=True)
        state: Dict[str, Dict] = {}
        for issue in issues:
            task_id = _extract_task_id(issue)
            if not task_id:
                continue
            labels = _normalize_labels(issue.get('labels'))
            description = str(issue.get('description') or '')
            description_fields = parse_task_description(description)
            scope = _label_value(labels, _GITLAB_SCOPE_PREFIX) or str(
                description_fields.get('scope') or ''
            )
            priority = _label_int_value(labels, _GITLAB_PRIORITY_PREFIX)
            if priority <= 0:
                priority = _safe_positive_int(description_fields.get('priority'), default=0)
            state[task_id] = {
                'task_id': task_id,
                'status': _status_from_issue(issue=issue, labels=labels),
                'title': str(issue.get('title') or ''),
                'scope': scope,
                'priority': priority,
                **build_task_description_state_fields(description_fields),
                'provider': 'gitlab',
                'iid': _safe_positive_int(issue.get('iid'), default=0),
                'state': str(issue.get('state') or ''),
            }
        return state, {
            'issues_scanned': len(issues),
            'tasks_indexed': len(state),
        }

    def create_work_item(self, payload: SimpleNamespace) -> int:
        """Create one task issue, or update if it already exists.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.
        """
        task_id = _payload_task_id(payload)
        existing = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if existing is not None:
            return self.update_work_item(payload)
        body = self._build_issue_payload(payload=payload, existing_labels=[])
        self._request(method='POST', path='issues', body=body)
        return 0

    def update_work_item(self, payload: SimpleNamespace) -> int:
        """Update one existing task issue.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        task_id = _payload_task_id(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = 'GitLab task not found for update: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        iid = _safe_positive_int(issue.get('iid'), default=0)
        if iid <= 0:
            message = 'GitLab issue IID missing for task: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        labels = _normalize_labels(issue.get('labels'))
        body = self._build_issue_payload(payload=payload, existing_labels=labels)
        self._request(method='PUT', path='issues/{0}'.format(iid), body=body)
        return 0

    def transition_work_item(self, payload: SimpleNamespace) -> int:
        """Transition task status via GitLab issue state and labels.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        task_id = _payload_task_id(payload)
        status = _payload_status(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = 'GitLab task not found for transition: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        iid = _safe_positive_int(issue.get('iid'), default=0)
        if iid <= 0:
            message = 'GitLab issue IID missing for task: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        labels = _build_gitlab_labels(
            payload=payload,
            task_id=task_id,
            status=status,
            existing_labels=_normalize_labels(issue.get('labels')),
        )
        body: Dict[str, object] = {'labels': ','.join(labels)}
        if status in _GITLAB_DONE_STATUSES:
            body['state_event'] = 'close'
        else:
            body['state_event'] = 'reopen'
        self._request(method='PUT', path='issues/{0}'.format(iid), body=body)
        reason = str(getattr(payload, 'reason', '') or '').strip()
        if reason:
            self._request(
                method='POST',
                path='issues/{0}/notes'.format(iid),
                body={'body': 'transition: {0}'.format(reason)},
            )
        return 0

    def _build_issue_payload(
        self,
        *,
        payload: SimpleNamespace,
        existing_labels: List[str],
    ) -> Dict[str, str]:
        """Build GitLab issue payload from work-item payload.

        Args:
            payload (SimpleNamespace): Input payload.
            existing_labels (List[str]): Input existing labels.

        Returns:
            Dict[str, str]: Computed result.
        """
        task_id = _payload_task_id(payload)
        status = _payload_status(payload)
        title = str(getattr(payload, 'title', '') or '').strip() or task_id
        labels = _build_gitlab_labels(
            payload=payload,
            task_id=task_id,
            status=status,
            existing_labels=existing_labels,
        )
        description = _build_gitlab_description(payload=payload, task_id=task_id, status=status)
        return {
            'title': title,
            'description': description,
            'labels': ','.join(labels),
        }

    def _find_issue_by_task_id(
        self,
        *,
        task_id: str,
        include_closed: bool,
    ) -> Optional[Dict[str, object]]:
        """Find a managed issue by embedded task marker.

        Args:
            task_id (str): Input task id.
            include_closed (bool): Input include closed.

        Returns:
            Optional[Dict[str, object]]: Computed result.
        """
        issues = self._list_managed_issues(include_closed=include_closed, search=task_id)
        for issue in issues:
            if _extract_task_id(issue) == task_id:
                return issue
        return None

    def _list_managed_issues(
        self,
        *,
        include_closed: bool,
        search: str = '',
    ) -> List[Dict[str, object]]:
        """List managed issues under the stable task label.

        Args:
            include_closed (bool): Input include closed.
            search (str): Input search.

        Returns:
            List[Dict[str, object]]: Computed result.
        """
        state = 'all' if include_closed else 'opened'
        rows: List[Dict[str, object]] = []
        for page in range(1, _GITLAB_MAX_PAGES + 1):
            query = {
                'state': state,
                'labels': _GITLAB_MANAGED_LABEL,
                'per_page': str(_GITLAB_PAGE_SIZE),
                'page': str(page),
            }
            if search:
                query['search'] = search
            payload = self._request(method='GET', path='issues', query=query)
            if not isinstance(payload, list) or not payload:
                break
            rows.extend(_coerce_dict_items(payload))
            if len(payload) < _GITLAB_PAGE_SIZE:
                break
        return rows

    def _request(
        self,
        *,
        method: str,
        path: str,
        query: Optional[Mapping[str, str]] = None,
        body: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Execute one GitLab API request.

        Args:
            method (str): Input method.
            path (str): Filesystem path.
            query (Optional[Mapping[str, str]]): Input query.
            body (Optional[Mapping[str, object]]): Input body.

        Returns:
            object: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        base = '{0}/api/v4/projects/{1}/{2}'.format(
            self.base_url,
            quote(str(self.project_id), safe=''),
            path.lstrip('/'),
        )
        if query:
            base = '{0}?{1}'.format(base, urlencode(query))
        payload = None
        if body is not None:
            payload = json.dumps(body, ensure_ascii=True).encode('utf-8')
        headers = {
            'PRIVATE-TOKEN': self.token,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        request = Request(base, data=payload, headers=headers, method=method)  # noqa: S310
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                text = decode_external_text(response.read())
        except HTTPError as exc:
            detail = decode_external_text(exc.read())
            message = 'GitLab task adapter request failed: method={0} path={1} status={2} detail={3}'.format(
                method,
                path,
                exc.code,
                detail.strip(),
            )
            raise RuntimeError(message) from exc
        except URLError as exc:
            message = 'GitLab task adapter request failed: method={0} path={1} reason={2}'.format(
                method,
                path,
                exc.reason,
            )
            raise RuntimeError(message) from exc
        if not text.strip():
            return {}
        try:
            return json.loads(text)
        except ValueError as exc:
            message = 'GitLab task adapter response is not valid JSON: method={0} path={1}'.format(
                method,
                path,
            )
            raise RuntimeError(message) from exc


# -- YouTrack adapter --


def _load_youtrack_state_impl() -> Tuple[Dict[str, Dict], Dict[str, object]]:
    """Load YouTrack-backed work-item state.

    Returns:
        Tuple[Dict[str, Dict], Dict[str, object]]: Computed result.
    """
    try:
        client = _make_youtrack_client()
        return client.load_task_state()
    except (ConfigError, RuntimeError) as exc:
        return {}, _state_error_metadata(exc, provider='youtrack')


def _run_youtrack_task_add_impl(payload: SimpleNamespace) -> int:
    """Run YouTrack create/upsert operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_youtrack_client()
        return client.create_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


def _run_youtrack_task_update_impl(payload: SimpleNamespace) -> int:
    """Run YouTrack update operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_youtrack_client()
        return client.update_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


def _run_youtrack_task_move_impl(payload: SimpleNamespace) -> int:
    """Run YouTrack transition operation.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        int: Computed result.
    """
    try:
        client = _make_youtrack_client()
        return client.transition_work_item(payload)
    except (ConfigError, RuntimeError):
        return 1


class _YouTrackTaskClient:
    """Minimal YouTrack issue adapter for task state and task mutations."""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        project: str,
        timeout_seconds: int,
    ) -> None:
        """Initialize the YouTrack task adapter.

        Args:
            base_url (str): Base YouTrack URL.
            token (str): YouTrack access token.
            project (str): YouTrack project identifier.
            timeout_seconds (int): HTTP timeout in seconds.
        """
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.project = project
        self.timeout_seconds = timeout_seconds

    def load_task_state(self) -> Tuple[Dict[str, Dict], Dict[str, object]]:
        """Load managed task state from YouTrack issues.

        Returns:
            Tuple[Dict[str, Dict], Dict[str, object]]: Computed result.
        """
        issues = self._list_managed_issues(include_closed=True)
        state: Dict[str, Dict] = {}
        for issue in issues:
            task_id = _extract_youtrack_task_id(issue)
            if not task_id:
                continue
            description = str(issue.get('description') or '')
            description_fields = parse_task_description(description)
            tags = _normalize_youtrack_tags(issue.get('tags'))
            scope = _youtrack_tag_value(tags, _YOUTRACK_SCOPE_PREFIX) or str(
                description_fields.get('scope') or ''
            )
            priority = _youtrack_tag_int_value(tags, _YOUTRACK_PRIORITY_PREFIX)
            if priority <= 0:
                priority = _safe_positive_int(description_fields.get('priority'), default=0)
            state[task_id] = {
                'task_id': task_id,
                'status': _status_from_youtrack_issue(issue=issue, tags=tags),
                'title': str(issue.get('summary') or ''),
                'scope': scope,
                'priority': priority,
                **build_task_description_state_fields(description_fields),
                'provider': 'youtrack',
                'id': str(issue.get('id') or ''),
                'id_readable': str(issue.get('idReadable') or ''),
            }
        return state, {
            'issues_scanned': len(issues),
            'tasks_indexed': len(state),
        }

    def create_work_item(self, payload: SimpleNamespace) -> int:
        """Create one task issue, or update if it already exists.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.
        """
        task_id = _payload_task_id(payload)
        existing = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if existing is not None:
            return self.update_work_item(payload)
        title = str(getattr(payload, 'title', '') or '').strip() or task_id
        status = _payload_status(payload)
        description = _build_youtrack_description(payload=payload, task_id=task_id, status=status)
        body = {
            'project': {'shortName': self.project},
            'summary': title,
            'description': description,
        }
        self._request(
            method='POST',
            path='issues',
            query={'fields': 'id,idReadable'},
            body=body,
        )
        return 0

    def update_work_item(self, payload: SimpleNamespace) -> int:
        """Update one existing task issue.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        task_id = _payload_task_id(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = 'YouTrack task not found for update: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        issue_id = str(issue.get('id') or '').strip()
        if not issue_id:
            message = 'YouTrack issue id missing for task: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        title = str(getattr(payload, 'title', '') or '').strip() or task_id
        status = _payload_status(payload)
        body = {
            'summary': title,
            'description': _build_youtrack_description(
                payload=payload, task_id=task_id, status=status
            ),
        }
        self._request(
            method='POST',
            path='issues/{0}'.format(quote(issue_id, safe='')),
            query={'fields': 'id,idReadable'},
            body=body,
        )
        return 0

    def transition_work_item(self, payload: SimpleNamespace) -> int:
        """Transition task status via YouTrack resolved state and tags.

        Args:
            payload (SimpleNamespace): Input payload.

        Returns:
            int: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        task_id = _payload_task_id(payload)
        status = _payload_status(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = 'YouTrack task not found for transition: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        issue_id = str(issue.get('id') or '').strip()
        if not issue_id:
            message = 'YouTrack issue id missing for task: task_id={0}'.format(task_id)
            raise RuntimeError(message)
        body: Dict[str, object] = {}
        body['resolved'] = _utc_now_ms() if status in _GITLAB_DONE_STATUSES else None
        self._request(
            method='POST',
            path='issues/{0}'.format(quote(issue_id, safe='')),
            query={'fields': 'id,idReadable,resolved'},
            body=body,
        )
        reason = str(getattr(payload, 'reason', '') or '').strip()
        if reason:
            self._request(
                method='POST',
                path='issues/{0}/comments'.format(quote(issue_id, safe='')),
                query={'fields': 'id'},
                body={'text': 'transition: {0}'.format(reason)},
            )
        return 0

    def _find_issue_by_task_id(
        self,
        *,
        task_id: str,
        include_closed: bool,
    ) -> Optional[Dict[str, object]]:
        """Find one managed issue by task marker.

        Args:
            task_id (str): Input task id.
            include_closed (bool): Input include closed.

        Returns:
            Optional[Dict[str, object]]: Computed result.
        """
        issues = self._list_managed_issues(include_closed=include_closed, text=task_id)
        for issue in issues:
            if _extract_youtrack_task_id(issue) == task_id:
                return issue
        return None

    def _list_managed_issues(
        self,
        *,
        include_closed: bool,
        text: str = '',
    ) -> List[Dict[str, object]]:
        """List managed YouTrack issues by project and managed markers.

        Args:
            include_closed (bool): Input include closed.
            text (str): Input text.

        Returns:
            List[Dict[str, object]]: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        rows: List[Dict[str, object]] = []
        use_tag_query = True
        page = 0
        while page < _YOUTRACK_MAX_PAGES:
            query = _build_youtrack_issue_query(
                project=self.project,
                include_managed_tag=use_tag_query,
                text=text,
            )
            try:
                payload = self._request(
                    method='GET',
                    path='issues',
                    query={
                        'query': query,
                        '$top': str(_YOUTRACK_PAGE_SIZE),
                        '$skip': str(page * _YOUTRACK_PAGE_SIZE),
                        'fields': 'id,idReadable,summary,description,resolved,tags(name)',
                    },
                )
            except RuntimeError as exc:
                if use_tag_query and _is_youtrack_invalid_query_error(exc):
                    use_tag_query = False
                    continue
                raise
            if not isinstance(payload, list) or not payload:
                if use_tag_query and page == 0:
                    use_tag_query = False
                    continue
                break
            issues = _coerce_dict_items(payload)
            issues = [item for item in issues if _is_managed_youtrack_issue(item)]
            if use_tag_query and page == 0 and not issues:
                use_tag_query = False
                continue
            if not include_closed:
                issues = [item for item in issues if not item.get('resolved')]
            rows.extend(issues)
            if len(payload) < _YOUTRACK_PAGE_SIZE:
                break
            page += 1
        return rows

    def _request(
        self,
        *,
        method: str,
        path: str,
        query: Optional[Mapping[str, str]] = None,
        body: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Execute one YouTrack API request.

        Args:
            method (str): Input method.
            path (str): Filesystem path.
            query (Optional[Mapping[str, str]]): Input query.
            body (Optional[Mapping[str, object]]): Input body.

        Returns:
            object: Computed result.

        Raises:
            RuntimeError: Raised when the operation fails.
        """
        base = '{0}/api/{1}'.format(self.base_url, path.lstrip('/'))
        if query:
            base = '{0}?{1}'.format(base, urlencode(query))
        payload = None
        if body is not None:
            payload = json.dumps(body, ensure_ascii=True).encode('utf-8')
        headers = {
            'Authorization': 'Bearer {0}'.format(self.token),
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        request = Request(base, data=payload, headers=headers, method=method)  # noqa: S310
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                text = decode_external_text(response.read())
        except HTTPError as exc:
            detail = decode_external_text(exc.read())
            message = (
                'YouTrack task adapter request failed: method={0} path={1} status={2} detail={3}'
            ).format(
                method,
                path,
                exc.code,
                detail.strip(),
            )
            raise RuntimeError(message) from exc
        except URLError as exc:
            message = 'YouTrack task adapter request failed: method={0} path={1} reason={2}'.format(
                method,
                path,
                exc.reason,
            )
            raise RuntimeError(message) from exc
        if not text.strip():
            return {}
        try:
            return json.loads(text)
        except ValueError as exc:
            message = (
                'YouTrack task adapter response is not valid JSON: method={0} path={1}'
            ).format(
                method,
                path,
            )
            raise RuntimeError(message) from exc


# ============================================================================
# Private Helpers
# ============================================================================


def _make_gitlab_client() -> _GitLabTaskClient:
    """Build a GitLab task client from environment values.

    Returns:
        _GitLabTaskClient: Computed result.
    """
    base_url = _required_env_value(GITLAB_URL_ENV, provider='gitlab')
    token = _required_env_value(GITLAB_TOKEN_ENV, provider='gitlab')
    project_id = _required_env_value(GITLAB_PROJECT_ID_ENV, provider='gitlab')
    timeout = _safe_positive_int(
        os.environ.get(GITLAB_TIMEOUT_ENV),
        default=GITLAB_TIMEOUT_DEFAULT,
    )
    return _GitLabTaskClient(
        base_url=base_url,
        token=token,
        project_id=project_id,
        timeout_seconds=timeout,
    )


def _make_youtrack_client() -> _YouTrackTaskClient:
    """Build a YouTrack task client from environment values.

    Returns:
        _YouTrackTaskClient: Computed result.
    """
    base_url = _required_env_value(YOUTRACK_URL_ENV, provider='youtrack')
    token = _required_env_value(YOUTRACK_TOKEN_ENV, provider='youtrack')
    project = _required_env_value(YOUTRACK_PROJECT_ENV, provider='youtrack')
    timeout = _safe_positive_int(
        os.environ.get(YOUTRACK_TIMEOUT_ENV),
        default=YOUTRACK_TIMEOUT_DEFAULT,
    )
    return _YouTrackTaskClient(
        base_url=base_url,
        token=token,
        project=project,
        timeout_seconds=timeout,
    )


def _payload_task_id(payload: SimpleNamespace) -> str:
    """Extract and validate task id from a payload.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        str: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    task_id = str(getattr(payload, 'task_id', '') or '').strip()
    if not task_id:
        raise ConfigError(
            'Task adapter payload missing task_id',
            key='task_id',
        )
    return task_id


def _payload_status(payload: SimpleNamespace) -> str:
    """Resolve normalized status from payload with a safe default.

    Args:
        payload (SimpleNamespace): Input payload.

    Returns:
        str: Computed result.
    """
    status = str(getattr(payload, 'status', '') or '').strip().lower()
    return status or 'next'


def _normalize_labels(raw: object) -> List[str]:
    """Normalize labels from list or comma-delimited string.

    Args:
        raw (object): Input raw.

    Returns:
        List[str]: Computed result.
    """
    if isinstance(raw, str):
        raw = [item.strip() for item in raw.split(',')]
    if not isinstance(raw, list):
        return []
    labels: List[str] = []
    for item in raw:
        token = str(item).strip()
        if token and token not in labels:
            labels.append(token)
    return labels


def _normalize_youtrack_tags(raw: object) -> List[str]:
    """Normalize YouTrack tags from API payload.

    Args:
        raw (object): Raw tag payload from API response.

    Returns:
        List[str]: Normalized tag names.
    """
    if not isinstance(raw, list):
        return []
    tags: List[str] = []
    for item in _coerce_dict_items(raw):
        entry = cast(Mapping[str, object], item)
        token = str(entry.get('name') or '').strip()
        if token and token not in tags:
            tags.append(token)
    return tags


def _coerce_dict_items(raw: object) -> List[Dict[str, object]]:
    """Normalize one list payload into dictionary rows only.

    Args:
        raw (object): Raw list-like API payload.

    Returns:
        List[Dict[str, object]]: Rows that are dictionaries.
    """
    if not isinstance(raw, list):
        return []
    rows: List[Dict[str, object]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        rows.append(cast(Dict[str, object], item))
    return rows


def _status_from_youtrack_issue(*, issue: Mapping[str, object], tags: List[str]) -> str:
    """Resolve task status from tags and then resolved field.

    Args:
        issue (Mapping[str, object]): Input issue.
        tags (List[str]): Input tags.

    Returns:
        str: Computed result.
    """
    status = _youtrack_tag_value(tags, _YOUTRACK_STATUS_PREFIX)
    if status:
        return status
    resolved = issue.get('resolved')
    if resolved:
        return 'done'
    description = str(issue.get('description') or '')
    status_from_metadata = str(parse_task_description(description).get('status') or '')
    if status_from_metadata:
        return status_from_metadata
    return 'next'


def _build_youtrack_issue_query(*, project: str, include_managed_tag: bool, text: str) -> str:
    """Build one YouTrack issue query string with optional managed-tag filter.

    Args:
        project (str): Input project.
        include_managed_tag (bool): Input include managed tag.
        text (str): Input text.

    Returns:
        str: Computed result.
    """
    query_parts = ['project: {0}'.format(project)]
    if include_managed_tag:
        query_parts.append('tag: {0}'.format(_YOUTRACK_MANAGED_TAG))
    if text:
        query_parts.append(text)
    return ' '.join(query_parts).strip()


def _is_youtrack_invalid_query_error(exc: RuntimeError) -> bool:
    """Return whether one adapter error indicates a query parsing failure.

    Args:
        exc (RuntimeError): Input exc.

    Returns:
        bool: Computed result.
    """
    message = str(exc).strip().lower()
    return 'status=400' in message and (
        'invalid_query' in message or '"error_field":"query"' in message
    )


def _is_managed_youtrack_issue(issue: Mapping[str, object]) -> bool:
    """Return whether an issue is managed by di-effect task markers.

    Args:
        issue (Mapping[str, object]): Input issue.

    Returns:
        bool: Computed result.
    """
    tags = _normalize_youtrack_tags(issue.get('tags'))
    if _YOUTRACK_MANAGED_TAG in tags:
        return True
    return bool(_extract_youtrack_task_id(issue))


def _youtrack_tag_value(tags: List[str], prefix: str) -> str:
    """Return one normalized tag value by prefix.

    Args:
        tags (List[str]): Input tags.
        prefix (str): Input prefix.

    Returns:
        str: Computed result.
    """
    target = prefix.lower()
    for tag in tags:
        token = str(tag).strip()
        if token.lower().startswith(target):
            return token[len(prefix) :].strip().lower()
    return ''


def _youtrack_tag_int_value(tags: List[str], prefix: str) -> int:
    """Return one integer tag value by prefix.

    Args:
        tags (List[str]): Input tags.
        prefix (str): Input prefix.

    Returns:
        int: Computed result.
    """
    value = _youtrack_tag_value(tags, prefix)
    return _safe_positive_int(value, default=0)


def _status_from_issue(*, issue: Mapping[str, object], labels: List[str]) -> str:
    """Resolve task status from labels and then from GitLab issue state.

    Args:
        issue (Mapping[str, object]): Input issue.
        labels (List[str]): Input labels.

    Returns:
        str: Computed result.
    """
    status = _label_value(labels, _GITLAB_STATUS_PREFIX)
    if status:
        return status
    state = str(issue.get('state') or '').strip().lower()
    if state == 'closed':
        return 'done'
    return 'next'


def _label_value(labels: List[str], prefix: str) -> str:
    """Return one normalized label value by prefix.

    Args:
        labels (List[str]): Input labels.
        prefix (str): Input prefix.

    Returns:
        str: Computed result.
    """
    target = prefix.lower()
    for label in labels:
        token = str(label).strip()
        if token.lower().startswith(target):
            return token[len(prefix) :].strip().lower()
    return ''


def _label_int_value(labels: List[str], prefix: str) -> int:
    """Return one integer label value by prefix.

    Args:
        labels (List[str]): Input labels.
        prefix (str): Input prefix.

    Returns:
        int: Computed result.
    """
    value = _label_value(labels, prefix)
    return _safe_positive_int(value, default=0)


def _build_gitlab_labels(
    *,
    payload: SimpleNamespace,
    task_id: str,
    status: str,
    existing_labels: List[str],
) -> List[str]:
    """Build managed labels while preserving unrelated existing labels.

    Args:
        payload (SimpleNamespace): Input payload.
        task_id (str): Input task id.
        status (str): Input status.
        existing_labels (List[str]): Input existing labels.

    Returns:
        List[str]: Computed result.
    """
    managed_prefixes = (
        _GITLAB_STATUS_PREFIX,
        _GITLAB_SCOPE_PREFIX,
        _GITLAB_OWNER_PREFIX,
        _GITLAB_RISK_PREFIX,
        _GITLAB_TYPE_PREFIX,
        _GITLAB_PRIORITY_PREFIX,
        'task-id::',
        'provider::',
    )
    labels = []
    for label in existing_labels:
        token = str(label).strip()
        if not token:
            continue
        if token == _GITLAB_MANAGED_LABEL:
            continue
        lower = token.lower()
        if any(lower.startswith(prefix) for prefix in managed_prefixes):
            continue
        labels.append(token)

    labels.extend(
        [
            _GITLAB_MANAGED_LABEL,
            _GITLAB_PROVIDER_LABEL,
            '{0}{1}'.format(_GITLAB_STATUS_PREFIX, _label_token(status)),
            'task-id::{0}'.format(_label_token(task_id)),
        ]
    )

    scope = str(getattr(payload, 'scope', '') or '').strip()
    if scope:
        labels.append('{0}{1}'.format(_GITLAB_SCOPE_PREFIX, _label_token(scope)))
    owner = str(getattr(payload, 'owner', '') or '').strip()
    if owner:
        labels.append('{0}{1}'.format(_GITLAB_OWNER_PREFIX, _label_token(owner)))
    risk_budget = str(getattr(payload, 'risk_budget', '') or '').strip()
    if risk_budget:
        labels.append('{0}{1}'.format(_GITLAB_RISK_PREFIX, _label_token(risk_budget)))
    commit_type = str(getattr(payload, 'commit_type', '') or '').strip()
    if commit_type:
        labels.append('{0}{1}'.format(_GITLAB_TYPE_PREFIX, _label_token(commit_type)))
    priority = _safe_positive_int(str(getattr(payload, 'priority', '') or ''), default=0)
    if priority > 0:
        labels.append('{0}{1}'.format(_GITLAB_PRIORITY_PREFIX, priority))
    return sorted(set(labels))


def _build_gitlab_description(
    *,
    payload: SimpleNamespace,
    task_id: str,
    status: str,
) -> str:
    """Build deterministic GitLab issue description for one task payload.

    Args:
        payload (SimpleNamespace): Input payload.
        task_id (str): Input task id.
        status (str): Input status.

    Returns:
        str: Computed result.
    """
    return _build_work_item_description(
        provider='gitlab',
        payload=payload,
        task_id=task_id,
        status=status,
    )


def _build_youtrack_tags(
    *,
    payload: SimpleNamespace,
    task_id: str,
    status: str,
    existing_tags: List[str],
) -> List[str]:
    """Build managed YouTrack tags while preserving unrelated existing tags.

    Args:
        payload (SimpleNamespace): Input payload.
        task_id (str): Input task id.
        status (str): Input status.
        existing_tags (List[str]): Input existing tags.

    Returns:
        List[str]: Computed result.
    """
    managed_prefixes = (
        _YOUTRACK_STATUS_PREFIX,
        _YOUTRACK_SCOPE_PREFIX,
        _YOUTRACK_OWNER_PREFIX,
        _YOUTRACK_RISK_PREFIX,
        _YOUTRACK_TYPE_PREFIX,
        _YOUTRACK_PRIORITY_PREFIX,
        _YOUTRACK_TASK_ID_PREFIX,
        'provider-',
    )
    tags = []
    for tag in existing_tags:
        token = str(tag).strip()
        if not token:
            continue
        if token == _YOUTRACK_MANAGED_TAG:
            continue
        lower = token.lower()
        if any(lower.startswith(prefix) for prefix in managed_prefixes):
            continue
        tags.append(token)
    tags.extend(
        [
            _YOUTRACK_MANAGED_TAG,
            _YOUTRACK_PROVIDER_TAG,
            '{0}{1}'.format(_YOUTRACK_STATUS_PREFIX, _label_token(status)),
            '{0}{1}'.format(_YOUTRACK_TASK_ID_PREFIX, _label_token(task_id)),
        ]
    )
    scope = str(getattr(payload, 'scope', '') or '').strip()
    if scope:
        tags.append('{0}{1}'.format(_YOUTRACK_SCOPE_PREFIX, _label_token(scope)))
    owner = str(getattr(payload, 'owner', '') or '').strip()
    if owner:
        tags.append('{0}{1}'.format(_YOUTRACK_OWNER_PREFIX, _label_token(owner)))
    risk_budget = str(getattr(payload, 'risk_budget', '') or '').strip()
    if risk_budget:
        tags.append('{0}{1}'.format(_YOUTRACK_RISK_PREFIX, _label_token(risk_budget)))
    commit_type = str(getattr(payload, 'commit_type', '') or '').strip()
    if commit_type:
        tags.append('{0}{1}'.format(_YOUTRACK_TYPE_PREFIX, _label_token(commit_type)))
    priority = _safe_positive_int(str(getattr(payload, 'priority', '') or ''), default=0)
    if priority > 0:
        tags.append('{0}{1}'.format(_YOUTRACK_PRIORITY_PREFIX, priority))
    return sorted(set(tags))


def _build_youtrack_description(
    *,
    payload: SimpleNamespace,
    task_id: str,
    status: str,
) -> str:
    """Build deterministic YouTrack issue description for one task payload.

    Args:
        payload (SimpleNamespace): Input payload.
        task_id (str): Input task id.
        status (str): Input status.

    Returns:
        str: Computed result.
    """
    return _build_work_item_description(
        provider='youtrack',
        payload=payload,
        task_id=task_id,
        status=status,
    )


def _build_work_item_description(
    *,
    provider: str,
    payload: SimpleNamespace,
    task_id: str,
    status: str,
) -> str:
    """Build deterministic issue description for one task payload/provider.

    Args:
        provider (str): Provider token to embed in metadata.
        payload (SimpleNamespace): Work-item payload namespace.
        task_id (str): Stable task identifier.
        status (str): Normalized work-item status.

    Returns:
        str: Markdown issue description.
    """
    goal = str(getattr(payload, 'goal', '') or '').strip() or 'No explicit goal provided.'
    acceptance_rows = _normalize_acceptance(getattr(payload, 'acceptance', []))
    files = str(getattr(payload, 'files', '') or '').strip()
    provider_token = str(provider).strip().lower() or 'unknown'
    lines = [
        '<!-- di-effect-work-item:{0} -->'.format(task_id),
        '',
        '## Goal',
        goal,
        '',
        '## Acceptance',
    ]
    if acceptance_rows:
        for item in acceptance_rows:
            lines.append('- {0}'.format(item))
    else:
        lines.append('- No explicit acceptance criteria provided.')
    lines.extend(
        ['', '## Metadata', *_work_item_metadata_lines(payload, provider_token, task_id, status)]
    )
    if files:
        lines.extend(['', '## Files', '- `{0}`'.format(files)])
    return '\n'.join(lines).rstrip() + '\n'


def _normalize_acceptance(raw: object) -> List[str]:
    """Normalize acceptance payload to a list of non-empty strings.

    Args:
        raw (object): Input raw.

    Returns:
        List[str]: Computed result.
    """
    if isinstance(raw, str):
        token = raw.strip()
        return [token] if token else []
    if not isinstance(raw, list):
        return []
    rows = []
    for item in raw:
        text = str(item).strip()
        if text:
            rows.append(text)
    return rows


def _work_item_metadata_lines(
    payload: SimpleNamespace,
    provider_token: str,
    task_id: str,
    status: str,
) -> List[str]:
    """Build stable metadata lines for one rendered work item."""
    lines = [
        '- provider: {0}'.format(provider_token),
        '- task_id: `{0}`'.format(task_id),
        '- status: `{0}`'.format(status),
    ]
    for key in ('scope', 'owner', 'risk_budget', 'commit_type', 'priority'):
        _append_metadata_line(lines, key, getattr(payload, key, ''))
    metadata = normalize_task_kernel_metadata_patch(payload)
    for key in TASK_KERNEL_METADATA_TEXT_FIELDS:
        _append_metadata_line(lines, key, metadata.get(key, ''))
    for key in TASK_KERNEL_METADATA_BOOL_FIELDS:
        _append_metadata_bool(lines, key, metadata.get(key, False))
    for key in TASK_KERNEL_METADATA_LIST_FIELDS:
        _append_metadata_tokens(lines, key, metadata.get(key, []))
    return lines


def _append_metadata_line(lines: List[str], key: str, value: object) -> None:
    """Append one scalar metadata line when populated."""
    token = str(value or '').strip()
    if token:
        lines.append('- {0}: `{1}`'.format(key, token))


def _append_metadata_bool(lines: List[str], key: str, value: object) -> None:
    """Append one boolean metadata line when True."""
    if bool(value):
        lines.append('- {0}: `true`'.format(key))


def _append_metadata_tokens(lines: List[str], key: str, raw: object) -> None:
    """Append one token-list metadata line when populated."""
    tokens = list(raw) if isinstance(raw, list) else []
    if tokens:
        lines.append('- {0}: `{1}`'.format(key, ', '.join(tokens)))


def _extract_task_id(issue: Mapping[str, object]) -> str:
    """Extract task id from issue description marker or fallback label.

    Args:
        issue (Mapping[str, object]): Input issue.

    Returns:
        str: Computed result.
    """
    description = str(issue.get('description') or '')
    match = _GITLAB_MARKER_RE.search(description)
    if match:
        return str(match.group(1))
    labels = _normalize_labels(issue.get('labels'))
    return _label_value(labels, 'task-id::')


def _extract_youtrack_task_id(issue: Mapping[str, object]) -> str:
    """Extract task id from YouTrack issue marker or managed tag.

    Args:
        issue (Mapping[str, object]): Input issue.

    Returns:
        str: Computed result.
    """
    description = str(issue.get('description') or '')
    match = _YOUTRACK_MARKER_RE.search(description)
    if match:
        return str(match.group(1))
    tags = _normalize_youtrack_tags(issue.get('tags'))
    return _youtrack_tag_value(tags, _YOUTRACK_TASK_ID_PREFIX)


def _label_token(value: str) -> str:
    """Normalize text into a label-safe token.

    Args:
        value (str): Input value.

    Returns:
        str: Computed result.
    """
    token = re.sub(r'[^a-z0-9._-]+', '-', str(value or '').strip().lower())
    token = re.sub(r'-{2,}', '-', token).strip('-')
    return token or 'unknown'


def _resolve_callable(*, module_path: str, callable_name: str) -> Callable[..., object]:
    """Resolve one callable from module path without static import edges.

    Args:
        module_path (str): Input module path.
        callable_name (str): Input callable name.

    Returns:
        Callable[..., object]: Computed result.

    Raises:
        TypeError: Raised when the resolved module attribute is not callable.
    """
    module = import_module(module_path)
    candidate = getattr(module, callable_name, None)
    if not callable(candidate):
        message = 'Resolved adapter attribute is not callable: module={0} name={1}'.format(
            module_path,
            callable_name,
        )
        raise TypeError(message)
    return cast(Callable[..., object], candidate)


def _required_env_value(name: str, *, provider: str) -> str:
    """Read one required non-placeholder environment variable.

    Args:
        name (str): Item name.
        provider (str): Input provider.

    Returns:
        str: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    raw = str(os.environ.get(name) or '').strip()
    if not raw or _looks_like_placeholder(raw):
        raise ConfigError(
            'Task adapter provider environment is missing',
            key='provider',
            provider=provider,
            missing=name,
        )
    return raw


def _looks_like_placeholder(raw: str) -> bool:
    """Return whether an env value looks like placeholder text.

    Args:
        raw (str): Input raw.

    Returns:
        bool: Computed result.
    """
    return is_generic_placeholder_value(raw)


def _state_error_metadata(exc: Exception, *, provider: str) -> Dict[str, object]:
    """Build one structured state-load error payload.

    Args:
        exc (Exception): Raised adapter exception.
        provider (str): Provider token.

    Returns:
        Dict[str, object]: Structured state-load error payload.
    """
    message = str(exc)
    status = _extract_error_status(message)
    return {
        'state_error': message,
        'state_error_provider': str(provider).strip().lower(),
        'state_error_status': status,
        'state_error_category': _classify_state_error(message, status=status),
    }


def _extract_error_status(message: str) -> Optional[int]:
    """Extract HTTP status code from adapter error text when available.

    Args:
        message (str): Adapter error text.

    Returns:
        Optional[int]: Parsed HTTP status code when found.
    """
    match = _STATE_ERROR_STATUS_RE.search(str(message or ''))
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def _classify_state_error(  # noqa: PLR0911
    message: str,
    *,
    status: Optional[int],
) -> str:
    """Classify one adapter state-load error into a stable category token.

    Args:
        message (str): Adapter error text.
        status (Optional[int]): Parsed HTTP status code when available.

    Returns:
        str: Stable error category token.
    """
    text = str(message or '').strip().lower()
    if status == _HTTP_STATUS_UNAUTHORIZED:
        return 'auth'
    if status == _HTTP_STATUS_FORBIDDEN:
        return 'permission'
    if status == _HTTP_STATUS_NOT_FOUND:
        return 'not_found'
    if isinstance(status, int) and _HTTP_STATUS_SERVER_MIN <= status < _HTTP_STATUS_SERVER_MAX:
        return 'provider_server'
    if 'not valid json' in text:
        return 'schema'
    if 'timed out' in text or 'temporary failure' in text or 'name or service not known' in text:
        return 'network'
    if 'reason=' in text:
        return 'network'
    if 'missing env' in text or ('missing' in text and 'environment' in text):
        return 'missing_env'
    return 'unknown'


def _safe_positive_int(raw: object, *, default: int) -> int:
    """Parse positive int with fallback.

    Args:
        raw (object): Input raw.
        default (int): Input default.

    Returns:
        int: Computed result.
    """
    try:
        value = int(str(raw or '').strip())
    except ValueError:
        return default
    if value < 1:
        return default
    return value


def _utc_now_ms() -> int:
    """Return current UTC timestamp in milliseconds.

    Returns:
        int: Computed result.
    """
    from datetime import datetime
    from datetime import timezone

    return int(datetime.now(timezone.utc).timestamp() * 1000)


def _require_supported_provider(
    provider_name: str,
    *,
    capability: str,
    allowed: Tuple[str, ...],
) -> None:
    """Require provider support for a capability.

    Args:
        provider_name (str): Input provider name.
        capability (str): Input capability.
        allowed (Tuple[str, ...]): Input allowed.

    Raises:
        _unsupported_provider_error: Raised when the operation fails.
    """
    if provider_name in allowed:
        return
    raise _unsupported_provider_error(provider_name, capability=capability, allowed=allowed)


def _unsupported_provider_error(
    provider_name: str,
    *,
    capability: str,
    allowed: Tuple[str, ...],
) -> ConfigError:
    """Build a normalized unsupported-provider error.

    Args:
        provider_name (str): Input provider name.
        capability (str): Input capability.
        allowed (Tuple[str, ...]): Input allowed.

    Returns:
        ConfigError: Computed result.
    """
    return ConfigError(
        'Unsupported work provider for task adapter capability',
        key='provider',
        provider=provider_name,
        capability=capability,
        allowed=', '.join(allowed),
    )
