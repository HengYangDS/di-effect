"""GitLab label helpers for managed work items.

Responsibility: Normalize managed-label state and derive task identity from GitLab issues.
Usage: Import from GitLab adapter internals and focused tests.
Boundary: Pure label semantics only; no HTTP or environment access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping

from di_effect_tooling.work_tracking.tasks.model import label_token
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_MANAGED_LABEL
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_MARKER_RE
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_PRIORITY_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_PROVIDER_LABEL
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import (
    _GITLAB_RESPONSIBLE_AGENT_PREFIX,
)
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import (
    _GITLAB_RETIRED_RESPONSIBILITY_PREFIX,
)
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_RISK_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_SCOPE_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_STATUS_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_TASK_ID_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.gitlab.constants import _GITLAB_TYPE_PREFIX
from di_effect_tooling.work_tracking.tasks.providers.payloads import payload_responsible_agent_id
from di_effect_tooling.work_tracking.tasks.providers.payloads import safe_positive_int

# ============================================================================
# Public API
# ============================================================================


def normalize_labels(raw: object) -> List[str]:
    """Normalize labels from a list or comma-delimited string."""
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


def label_value(labels: List[str], prefix: str) -> str:
    """Return one normalized label value by prefix."""
    target = prefix.lower()
    for label in labels:
        token = str(label).strip()
        if token.lower().startswith(target):
            return token[len(prefix) :].strip().lower()
    return ''


def label_int_value(labels: List[str], prefix: str) -> int:
    """Return one integer label value by prefix."""
    value = label_value(labels, prefix)
    return safe_positive_int(value, default=0)


def status_from_issue(*, issue: Mapping[str, object], labels: List[str]) -> str:
    """Resolve task status from labels and then from GitLab issue state."""
    status = label_value(labels, _GITLAB_STATUS_PREFIX)
    if status:
        return status
    state = str(issue.get('state') or '').strip().lower()
    if state == 'closed':
        return 'done'
    return 'next'


def build_gitlab_labels(
    *,
    payload: object,
    task_id: str,
    status: str,
    existing_labels: List[str],
) -> List[str]:
    """Build managed labels while preserving unrelated existing labels."""
    managed_prefixes = (
        _GITLAB_STATUS_PREFIX,
        _GITLAB_SCOPE_PREFIX,
        _GITLAB_RESPONSIBLE_AGENT_PREFIX,
        _GITLAB_RETIRED_RESPONSIBILITY_PREFIX,
        _GITLAB_RISK_PREFIX,
        _GITLAB_TYPE_PREFIX,
        _GITLAB_PRIORITY_PREFIX,
        _GITLAB_TASK_ID_PREFIX,
        'provider::',
    )
    labels: List[str] = []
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
            f'{_GITLAB_STATUS_PREFIX}{label_token(status)}',
            f'{_GITLAB_TASK_ID_PREFIX}{label_token(task_id)}',
        ]
    )
    scope = str(getattr(payload, 'scope', '') or '').strip()
    if scope:
        labels.append(f'{_GITLAB_SCOPE_PREFIX}{label_token(scope)}')
    responsible_agent_id = payload_responsible_agent_id(payload)
    if responsible_agent_id:
        labels.append(f'{_GITLAB_RESPONSIBLE_AGENT_PREFIX}{label_token(responsible_agent_id)}')
    risk_budget = str(getattr(payload, 'risk_budget', '') or '').strip()
    if risk_budget:
        labels.append(f'{_GITLAB_RISK_PREFIX}{label_token(risk_budget)}')
    commit_type = str(getattr(payload, 'commit_type', '') or '').strip()
    if commit_type:
        labels.append(f'{_GITLAB_TYPE_PREFIX}{label_token(commit_type)}')
    priority = safe_positive_int(str(getattr(payload, 'priority', '') or ''), default=0)
    if priority > 0:
        labels.append(f'{_GITLAB_PRIORITY_PREFIX}{priority}')
    return sorted(set(labels))


def extract_task_id(issue: Mapping[str, object]) -> str:
    """Extract task id from issue description marker or fallback label."""
    description = str(issue.get('description') or '')
    match = _GITLAB_MARKER_RE.search(description)
    if match:
        return str(match.group(1))
    labels = normalize_labels(issue.get('labels'))
    return label_value(labels, _GITLAB_TASK_ID_PREFIX)
