"""GitLab HTTP client for managed work-item operations.

Responsibility: Implement GitLab issue listing and mutation for managed work items.
Usage: Import from the GitLab adapter layer and focused tests.
Boundary: GitLab-specific HTTP and issue payload behavior only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import quote
from urllib.parse import urlencode
from urllib.request import Request
from urllib.request import urlopen

from di_effect_tooling.process.commands.results.access import decode_external_text
from di_effect_tooling.work_tracking.tasks.model import DONE_STATUSES
from di_effect_tooling.work_tracking.tasks.model import TaskState
from di_effect_tooling.work_tracking.tasks.model import payload_status
from di_effect_tooling.work_tracking.tasks.model import payload_task_id
from di_effect_tooling.work_tracking.tasks.providers.descriptions import build_gitlab_description
from di_effect_tooling.work_tracking.tasks.providers.descriptions import (
    build_task_description_state_fields,
)
from di_effect_tooling.work_tracking.tasks.providers.descriptions import parse_task_description
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_MANAGED_LABEL
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_MAX_PAGES
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_PAGE_SIZE
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_PRIORITY_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_SCOPE_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import build_gitlab_labels
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import extract_task_id
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import label_int_value
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import label_value
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import normalize_labels
from di_effect_tooling.work_tracking.tasks.providers.gitlab.labels import status_from_issue
from di_effect_tooling.work_tracking.tasks.providers.payloads import coerce_dict_items
from di_effect_tooling.work_tracking.tasks.providers.payloads import safe_positive_int

# ============================================================================
# Public API
# ============================================================================


class GitLabTaskClient:
    """Minimal GitLab issue adapter for task state and task mutations."""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        project_id: str,
        timeout_seconds: int,
    ) -> None:
        """Initialize the GitLab issue adapter."""
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.project_id = project_id
        self.timeout_seconds = timeout_seconds

    def load_task_state(self) -> TaskState:
        """Load managed task state from GitLab."""
        issues = self._list_managed_issues(include_closed=True)
        state: Dict[str, Dict] = {}
        for issue in issues:
            task_id = extract_task_id(issue)
            if not task_id:
                continue
            labels = normalize_labels(issue.get('labels'))
            description = str(issue.get('description') or '')
            description_fields = parse_task_description(description)
            scope = label_value(labels, _GITLAB_SCOPE_PREFIX) or str(
                description_fields.get('scope') or ''
            )
            priority = label_int_value(labels, _GITLAB_PRIORITY_PREFIX)
            if priority <= 0:
                priority = safe_positive_int(description_fields.get('priority'), default=0)
            state[task_id] = {
                'task_id': task_id,
                'status': status_from_issue(issue=issue, labels=labels),
                'title': str(issue.get('title') or ''),
                'scope': scope,
                'priority': priority,
                **build_task_description_state_fields(description_fields),
                'provider': 'gitlab',
                'iid': safe_positive_int(issue.get('iid'), default=0),
                'state': str(issue.get('state') or ''),
            }
        return state, {
            'issues_scanned': len(issues),
            'tasks_indexed': len(state),
        }

    def create_work_item(self, payload: object) -> int:
        """Create one task issue, or update if it already exists."""
        task_id = payload_task_id(payload)
        existing = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if existing is not None:
            return self.update_work_item(payload)
        body = self._build_issue_payload(payload=payload, existing_labels=[])
        self._request(method='POST', path='issues', body=body)
        return 0

    def update_work_item(self, payload: object) -> int:
        """Update one existing task issue."""
        task_id = payload_task_id(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = f'GitLab task not found for update: task_id={task_id}'
            raise RuntimeError(message)
        iid = safe_positive_int(issue.get('iid'), default=0)
        if iid <= 0:
            message = f'GitLab issue IID missing for task: task_id={task_id}'
            raise RuntimeError(message)
        labels = normalize_labels(issue.get('labels'))
        body = self._build_issue_payload(payload=payload, existing_labels=labels)
        self._request(method='PUT', path=f'issues/{iid}', body=body)
        return 0

    def transition_work_item(self, payload: object) -> int:
        """Transition task status via GitLab issue state and labels."""
        task_id = payload_task_id(payload)
        status = payload_status(payload)
        issue = self._find_issue_by_task_id(task_id=task_id, include_closed=True)
        if issue is None:
            message = f'GitLab task not found for transition: task_id={task_id}'
            raise RuntimeError(message)
        iid = safe_positive_int(issue.get('iid'), default=0)
        if iid <= 0:
            message = f'GitLab issue IID missing for task: task_id={task_id}'
            raise RuntimeError(message)
        labels = build_gitlab_labels(
            payload=payload,
            task_id=task_id,
            status=status,
            existing_labels=normalize_labels(issue.get('labels')),
        )
        body: Dict[str, object] = {'labels': ','.join(labels)}
        body['state_event'] = 'close' if status in DONE_STATUSES else 'reopen'
        self._request(method='PUT', path=f'issues/{iid}', body=body)
        reason = str(getattr(payload, 'reason', '') or '').strip()
        if reason:
            self._request(
                method='POST',
                path=f'issues/{iid}/notes',
                body={'body': f'transition: {reason}'},
            )
        return 0

    def _build_issue_payload(
        self,
        *,
        payload: object,
        existing_labels: List[str],
    ) -> Dict[str, str]:
        task_id = payload_task_id(payload)
        status = payload_status(payload)
        title = str(getattr(payload, 'title', '') or '').strip() or task_id
        labels = build_gitlab_labels(
            payload=payload,
            task_id=task_id,
            status=status,
            existing_labels=existing_labels,
        )
        description = build_gitlab_description(payload=payload, task_id=task_id, status=status)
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
        issues = self._list_managed_issues(include_closed=include_closed, search=task_id)
        for issue in issues:
            if extract_task_id(issue) == task_id:
                return issue
        return None

    def _list_managed_issues(
        self,
        *,
        include_closed: bool,
        search: str = '',
    ) -> List[Dict[str, object]]:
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
            rows.extend(coerce_dict_items(payload))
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
        base = '{}/api/v4/projects/{}/{}'.format(
            self.base_url,
            quote(str(self.project_id), safe=''),
            path.lstrip('/'),
        )
        if query:
            base = f'{base}?{urlencode(query)}'
        request_payload = None
        if body is not None:
            request_payload = json.dumps(body, ensure_ascii=True).encode('utf-8')
        headers = {
            'PRIVATE-TOKEN': self.token,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        request = Request(base, data=request_payload, headers=headers, method=method)  # noqa: S310
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                text = decode_external_text(response.read())
        except HTTPError as exc:
            detail = decode_external_text(exc.read())
            message = f'GitLab task adapter request failed: method={method} path={path} status={exc.code} detail={detail.strip()}'
            raise RuntimeError(message) from exc
        except URLError as exc:
            message = f'GitLab task adapter request failed: method={method} path={path} reason={exc.reason}'
            raise RuntimeError(message) from exc
        if not text.strip():
            return {}
        try:
            return json.loads(text)
        except ValueError as exc:
            message = f'GitLab task adapter response is not valid JSON: method={method} path={path}'
            raise RuntimeError(message) from exc
