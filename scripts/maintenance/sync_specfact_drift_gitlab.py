#!/usr/bin/env python
"""Sync SpecFact drift findings into GitLab issues with owner and SLA labels."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
import re
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import quote
from urllib.parse import urlencode
from urllib.request import Request
from urllib.request import urlopen

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    drift_report='var/artifacts/specfact/drift_report.json',
    report_json='var/artifacts/specfact/drift_issue_sync.json',
    sync_label='specfact-drift',
    default_owner='architecture-committee',
    default_sla_days=7,
    max_findings=50,
    max_issue_pages=5,
    close_resolved=False,
    apply=False,
    resolve_existing=False,
    require_specfact=False,
    timeout_seconds=20,
)

_SEVERITY_SLA_DAYS = {
    'critical': 1,
    'high': 3,
    'medium': 7,
    'low': 14,
}
_OPEN_STATES = {'open', 'opened', 'active', 'todo', 'new', 'in_progress'}
_MARKER_RE = re.compile(r'di-effect-specfact-drift-key:([a-f0-9]{8,64})')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync SpecFact drift findings into GitLab issues.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    drift_report: str = typer.Option(
        _DEFAULTS.drift_report,
        '--drift-report',
        help='SpecFact drift report JSON path.',
    ),
    report_json: str = typer.Option(
        _DEFAULTS.report_json,
        '--report-json',
        help='Sync report JSON path.',
    ),
    sync_label: str = typer.Option(
        _DEFAULTS.sync_label,
        '--sync-label',
        help='GitLab label used to scope managed drift issues.',
    ),
    default_owner: str = typer.Option(
        _DEFAULTS.default_owner,
        '--default-owner',
        help='Fallback owner tag when finding owner is not provided.',
    ),
    default_sla_days: int = typer.Option(
        _DEFAULTS.default_sla_days,
        '--default-sla-days',
        min=1,
        help='Fallback SLA days when finding does not provide SLA.',
    ),
    max_findings: int = typer.Option(
        _DEFAULTS.max_findings,
        '--max-findings',
        min=1,
        help='Maximum findings to process per run.',
    ),
    max_issue_pages: int = typer.Option(
        _DEFAULTS.max_issue_pages,
        '--max-issue-pages',
        min=1,
        help='Maximum GitLab issue pages to read when listing managed issues.',
    ),
    close_resolved: bool = typer.Option(
        _DEFAULTS.close_resolved,
        '--close-resolved/--no-close-resolved',
        help='Close managed issues not present in current drift findings.',
    ),
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply',
        help='Apply remote issue create/update/close actions.',
    ),
    resolve_existing: bool = typer.Option(
        _DEFAULTS.resolve_existing,
        '--resolve-existing/--no-resolve-existing',
        help='Query existing GitLab issues in dry-run mode for accurate upsert planning.',
    ),
    require_specfact: bool = typer.Option(
        _DEFAULTS.require_specfact,
        '--require-specfact',
        help='Fail when drift report is missing or invalid.',
    ),
    timeout_seconds: int = typer.Option(
        _DEFAULTS.timeout_seconds,
        '--timeout-seconds',
        min=1,
        help='HTTP timeout for GitLab API calls.',
    ),
    gitlab_url: Optional[str] = typer.Option(
        None,
        '--gitlab-url',
        help='GitLab base URL (defaults to DI_EFFECT_GITLAB_URL).',
    ),
    gitlab_token: Optional[str] = typer.Option(
        None,
        '--gitlab-token',
        help='GitLab API token (defaults to DI_EFFECT_GITLAB_TOKEN).',
    ),
    gitlab_project_id: Optional[str] = typer.Option(
        None,
        '--gitlab-project-id',
        help='GitLab project id/path (defaults to DI_EFFECT_GITLAB_PROJECT_ID).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run SpecFact drift sync command."""
    args = SimpleNamespace(
        drift_report=drift_report,
        report_json=report_json,
        sync_label=sync_label,
        default_owner=default_owner,
        default_sla_days=default_sla_days,
        max_findings=max_findings,
        max_issue_pages=max_issue_pages,
        close_resolved=close_resolved,
        apply=apply,
        resolve_existing=resolve_existing,
        require_specfact=require_specfact,
        timeout_seconds=timeout_seconds,
        gitlab_url=gitlab_url,
        gitlab_token=gitlab_token,
        gitlab_project_id=gitlab_project_id,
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
    """Execute drift sync planning and optional GitLab apply."""
    root = repo_root()
    drift_report_path = root / str(args.drift_report)
    report_path = root / str(args.report_json)
    specfact_required = bool(args.require_specfact) or _env_flag(
        os.environ,
        'DI_EFFECT_SPECFACT_REQUIRED',
    )

    findings, findings_errors = _load_findings(
        path=drift_report_path,
        default_owner=str(args.default_owner),
        default_sla_days=int(args.default_sla_days),
        max_findings=int(args.max_findings),
    )
    report_missing = not drift_report_path.exists()
    warnings: List[str] = []
    if report_missing:
        message = 'drift report not found: {0}'.format(drift_report_path)
        if specfact_required:
            findings_errors.append(message)
        else:
            warnings.append(message)

    existing: List[Dict[str, object]] = []
    credentials = _resolve_gitlab_credentials(
        args=args,
        environ=os.environ,
    )
    can_query_remote = bool(credentials['ready'])
    should_query_remote = bool(args.apply or args.resolve_existing)
    if can_query_remote and should_query_remote:
        client = _GitLabIssueClient(
            base_url=str(credentials['gitlab_url']),
            token=str(credentials['gitlab_token']),
            project_id=str(credentials['gitlab_project_id']),
            timeout_seconds=int(args.timeout_seconds),
        )
        try:
            existing = client.list_open_issues(
                sync_label=str(args.sync_label),
                max_pages=int(args.max_issue_pages),
            )
        except RuntimeError as exc:
            findings_errors.append(str(exc))
            can_query_remote = False
    elif bool(args.apply):
        findings_errors.append('apply requested but GitLab credentials are incomplete')

    plan = _plan_actions(
        findings=findings,
        existing_issues=existing,
        sync_label=str(args.sync_label),
        close_resolved=bool(args.close_resolved),
    )
    actions = _preview_actions(plan)
    apply_errors: List[str] = []

    if bool(args.apply) and can_query_remote:
        client = _GitLabIssueClient(
            base_url=str(credentials['gitlab_url']),
            token=str(credentials['gitlab_token']),
            project_id=str(credentials['gitlab_project_id']),
            timeout_seconds=int(args.timeout_seconds),
        )
        actions, apply_errors = _apply_actions(plan=plan, client=client)
    elif bool(args.apply):
        apply_errors.append('GitLab apply skipped: credentials or remote connectivity unavailable')

    hard_errors = list(findings_errors) + list(apply_errors)

    payload = {
        'generated_at': _utc_now(),
        'inputs': {
            'drift_report': str(drift_report_path),
            'report_json': str(report_path),
            'sync_label': str(args.sync_label),
            'default_owner': str(args.default_owner),
            'default_sla_days': int(args.default_sla_days),
            'max_findings': int(args.max_findings),
            'max_issue_pages': int(args.max_issue_pages),
            'close_resolved': bool(args.close_resolved),
            'apply': bool(args.apply),
            'resolve_existing': bool(args.resolve_existing),
            'require_specfact': bool(specfact_required),
        },
        'metrics': {
            'findings': len(findings),
            'existing_issues': len(existing),
            'planned_actions': len(plan),
            'applied_actions': len(actions),
            'warnings': len(warnings),
            'errors': len(hard_errors),
        },
        'credentials': {
            'ready': bool(credentials['ready']),
            'missing': list(credentials['missing']),
        },
        'warnings': warnings,
        'findings_errors': findings_errors,
        'apply_errors': apply_errors,
        'actions': actions,
    }
    _write_json(report_path, payload)
    emit_line(
        'SpecFact drift sync: findings={0} planned={1} applied={2} errors={3} report={4}'.format(
            len(findings),
            len(plan),
            len(actions),
            len(hard_errors),
            report_path,
        )
    )
    return 1 if hard_errors else 0


def _resolve_gitlab_credentials(
    *,
    args: SimpleNamespace,
    environ: Mapping[str, str],
) -> Dict[str, object]:
    """Resolve GitLab credentials from CLI and env."""
    payload = {
        'gitlab_url': str(args.gitlab_url or environ.get('DI_EFFECT_GITLAB_URL') or '').strip(),
        'gitlab_token': str(
            args.gitlab_token or environ.get('DI_EFFECT_GITLAB_TOKEN') or ''
        ).strip(),
        'gitlab_project_id': str(
            args.gitlab_project_id or environ.get('DI_EFFECT_GITLAB_PROJECT_ID') or ''
        ).strip(),
    }
    missing = [name for name, value in payload.items() if not value]
    payload['missing'] = missing
    payload['ready'] = not missing
    return payload


def _load_findings(
    *,
    path: Path,
    default_owner: str,
    default_sla_days: int,
    max_findings: int,
) -> tuple:
    """Load and normalize drift findings from a report file."""
    if not path.exists():
        return [], []
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return [], ['invalid JSON in drift report: {0}'.format(path)]
    rows = _extract_raw_findings(payload)
    findings: List[Dict[str, object]] = []
    errors: List[str] = []
    for row in rows:
        finding = _normalize_finding(
            row=row,
            default_owner=default_owner,
            default_sla_days=default_sla_days,
        )
        if finding is None:
            continue
        findings.append(finding)
        if len(findings) >= max_findings:
            break
    if not findings and rows:
        errors.append('no actionable drift findings after normalization')
    return findings, errors


def _extract_raw_findings(payload: object) -> List[object]:
    """Extract candidate findings from accepted report structures."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ('findings', 'drifts', 'items', 'issues', 'results'):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    if _looks_like_finding(payload):
        return [payload]
    return []


def _normalize_finding(
    *,
    row: object,
    default_owner: str,
    default_sla_days: int,
) -> Optional[Dict[str, object]]:
    """Normalize one finding row to the drift issue contract."""
    if isinstance(row, str):
        row = {'title': row}
    if not isinstance(row, dict):
        return None
    state = str(row.get('state') or row.get('status') or '').strip().lower()
    if state and state not in _OPEN_STATES:
        return None
    title = _first_text(row, ('title', 'summary', 'message', 'name', 'rule'))
    if not title:
        return None
    description = (
        _first_text(
            row,
            ('description', 'details', 'evidence', 'reason', 'body'),
        )
        or 'No extra details provided.'
    )
    severity = _normalize_severity(_first_text(row, ('severity', 'level', 'priority')))
    owner = _first_text(row, ('owner', 'assignee', 'team')) or default_owner
    sla_days = _parse_positive_int(row.get('sla_days') or row.get('sla'))
    if sla_days is None:
        sla_days = int(_SEVERITY_SLA_DAYS.get(severity, default_sla_days))
    source_path = _first_text(row, ('path', 'file', 'source_path', 'doc'))
    line = _parse_positive_int(row.get('line') or row.get('line_no'))
    finding_id = _first_text(row, ('id', 'finding_id', 'key', 'rule_id'))
    raw_labels = row.get('labels')
    labels = _normalize_labels(raw_labels)
    key = _finding_key(
        finding_id=finding_id,
        title=title,
        source_path=source_path,
        severity=severity,
    )
    return {
        'key': key,
        'finding_id': finding_id,
        'title': title.strip(),
        'description': description.strip(),
        'severity': severity,
        'owner': owner.strip().lower().replace(' ', '-'),
        'sla_days': int(sla_days),
        'source_path': source_path or '',
        'line': int(line) if line is not None else 0,
        'labels': labels,
    }


def _plan_actions(
    *,
    findings: Sequence[Dict[str, object]],
    existing_issues: Sequence[Dict[str, object]],
    sync_label: str,
    close_resolved: bool,
) -> List[Dict[str, object]]:
    """Plan create/update/close actions with deterministic idempotence keys."""
    by_key = _index_existing_issues(existing_issues)
    planned: List[Dict[str, object]] = []
    seen_keys = set()
    for finding in findings:
        key = str(finding.get('key') or '')
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        payload = _build_issue_payload(finding=finding, sync_label=sync_label)
        current = by_key.get(key)
        if current is None:
            planned.append({'operation': 'create', 'key': key, 'payload': payload})
            continue
        iid = int(current.get('iid') or 0)
        if _issue_needs_update(current=current, desired=payload):
            planned.append({'operation': 'update', 'key': key, 'iid': iid, 'payload': payload})
        else:
            planned.append({'operation': 'unchanged', 'key': key, 'iid': iid, 'payload': payload})
    if close_resolved:
        for key, issue in by_key.items():
            if key in seen_keys:
                continue
            iid = int(issue.get('iid') or 0)
            if iid > 0:
                planned.append({'operation': 'close', 'key': key, 'iid': iid, 'payload': {}})
    return planned


def _build_issue_payload(*, finding: Mapping[str, object], sync_label: str) -> Dict[str, object]:
    """Build GitLab issue payload from one normalized finding."""
    severity = str(finding.get('severity') or 'medium')
    owner = str(finding.get('owner') or 'unknown')
    sla_days = int(finding.get('sla_days') or _SEVERITY_SLA_DAYS.get(severity, 7))
    key = str(finding.get('key') or '')
    title = '[SpecFact Drift][{0}] {1}'.format(severity.upper(), str(finding.get('title') or ''))
    due_date = (datetime.now(timezone.utc) + timedelta(days=sla_days)).strftime('%Y-%m-%d')
    labels = [sync_label, 'severity::{0}'.format(severity), 'owner::{0}'.format(owner)]
    labels.append('sla::{0}d'.format(sla_days))
    labels.extend(_normalize_labels(finding.get('labels')))
    labels = sorted(set(labels))
    description_lines = [
        '<!-- di-effect-specfact-drift-key:{0} -->'.format(key),
        '',
        '## Drift Summary',
        '',
        '- Severity: `{0}`'.format(severity),
        '- Owner: `{0}`'.format(owner),
        '- SLA: `{0}` days'.format(sla_days),
    ]
    source_path = str(finding.get('source_path') or '')
    line = int(finding.get('line') or 0)
    if source_path:
        source_ref = source_path
        if line > 0:
            source_ref = '{0}:{1}'.format(source_ref, line)
        description_lines.append('- Source: `{0}`'.format(source_ref))
    finding_id = str(finding.get('finding_id') or '')
    if finding_id:
        description_lines.append('- Finding ID: `{0}`'.format(finding_id))
    description_lines.extend(
        [
            '',
            '## Details',
            '',
            str(finding.get('description') or 'No details provided.'),
            '',
            '## Remediation Contract',
            '',
            '1. Align implementation with OpenSpec and current decision records.',
            '1. Close this issue only after drift report no longer contains this key.',
        ]
    )
    return {
        'title': title,
        'description': '\n'.join(description_lines).rstrip() + '\n',
        'labels': labels,
        'due_date': due_date,
    }


def _index_existing_issues(issues: Sequence[Dict[str, object]]) -> Dict[str, Dict[str, object]]:
    """Index existing issues by drift idempotence marker key."""
    mapping: Dict[str, Dict[str, object]] = {}
    for issue in issues:
        description = str(issue.get('description') or '')
        match = _MARKER_RE.search(description)
        if not match:
            continue
        key = match.group(1)
        if key not in mapping:
            mapping[key] = issue
    return mapping


def _issue_needs_update(*, current: Mapping[str, object], desired: Mapping[str, object]) -> bool:
    """Return True if issue title/description/labels/due_date drifted."""
    current_labels = _normalize_labels(current.get('labels'))
    desired_labels = _normalize_labels(desired.get('labels'))
    return bool(
        str(current.get('title') or '') != str(desired.get('title') or '')
        or str(current.get('description') or '') != str(desired.get('description') or '')
        or current_labels != desired_labels
        or str(current.get('due_date') or '') != str(desired.get('due_date') or '')
    )


def _preview_actions(plan: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Render dry-run action records."""
    return [_action_record(item, status='planned', error='') for item in plan]


def _apply_actions(
    *,
    plan: Sequence[Dict[str, object]],
    client: '_GitLabIssueClient',
) -> tuple:
    """Apply planned actions through GitLab API."""
    actions: List[Dict[str, object]] = []
    errors: List[str] = []
    for item in plan:
        operation = str(item.get('operation') or '')
        try:
            if operation == 'create':
                created = client.create_issue(payload=item['payload'])
                actions.append(
                    _action_record(item, status='created', error='', issue_iid=created.get('iid'))
                )
                continue
            if operation == 'update':
                updated = client.update_issue(
                    iid=int(item.get('iid') or 0), payload=item['payload']
                )
                actions.append(
                    _action_record(item, status='updated', error='', issue_iid=updated.get('iid'))
                )
                continue
            if operation == 'close':
                closed = client.close_issue(iid=int(item.get('iid') or 0))
                actions.append(
                    _action_record(item, status='closed', error='', issue_iid=closed.get('iid'))
                )
                continue
            actions.append(_action_record(item, status='unchanged', error=''))
        except RuntimeError as exc:
            errors.append(str(exc))
            actions.append(_action_record(item, status='failed', error=str(exc)))
    return actions, errors


def _action_record(
    item: Mapping[str, object],
    *,
    status: str,
    error: str,
    issue_iid: Optional[object] = None,
) -> Dict[str, object]:
    """Build action result payload."""
    return {
        'operation': str(item.get('operation') or ''),
        'status': status,
        'key': str(item.get('key') or ''),
        'iid': int(issue_iid or item.get('iid') or 0),
        'title': str((item.get('payload') or {}).get('title') or ''),
        'error': error,
    }


def _env_flag(environ: Mapping[str, str], name: str) -> bool:
    """Return boolean env flag value."""
    value = str(environ.get(name) or '').strip().lower()
    return value in {'1', 'true', 'yes', 'on'}


def _normalize_severity(raw: Optional[str]) -> str:
    """Normalize severity to the supported severity set."""
    token = str(raw or '').strip().lower()
    if token in _SEVERITY_SLA_DAYS:
        return token
    return 'medium'


def _parse_positive_int(raw: object) -> Optional[int]:
    """Parse positive integer safely."""
    try:
        value = int(str(raw))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def _first_text(row: Mapping[str, object], keys: Sequence[str]) -> str:
    """Return first non-empty string value from keys."""
    for key in keys:
        value = row.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return ''


def _normalize_labels(raw: object) -> List[str]:
    """Normalize labels from list or comma-delimited string."""
    labels: List[str] = []
    if isinstance(raw, str):
        raw = [item.strip() for item in raw.split(',')]
    if not isinstance(raw, list):
        return labels
    for item in raw:
        text = str(item).strip()
        if not text:
            continue
        labels.append(text)
    return sorted(set(labels))


def _finding_key(
    *,
    finding_id: str,
    title: str,
    source_path: str,
    severity: str,
) -> str:
    """Build deterministic idempotence key for one drift finding."""
    source = '|'.join([finding_id or '', title.strip(), source_path.strip(), severity.strip()])
    digest = hashlib.sha1(source.encode('utf-8')).hexdigest()
    return digest[:16]


def _looks_like_finding(payload: Mapping[str, object]) -> bool:
    """Return True if dict payload can be treated as one finding."""
    return bool(
        payload.get('title')
        or payload.get('summary')
        or payload.get('message')
        or payload.get('description')
    )


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n', encoding='utf-8'
    )


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class _GitLabIssueClient:
    """Minimal GitLab issue API client for drift sync."""

    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        project_id: str,
        timeout_seconds: int,
    ) -> None:
        """Initialize client with GitLab project-scoped credentials."""
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.project_id = project_id
        self.timeout_seconds = timeout_seconds

    def list_open_issues(self, *, sync_label: str, max_pages: int) -> List[Dict[str, object]]:
        """List open issues under the sync label."""
        issues: List[Dict[str, object]] = []
        for page in range(1, max_pages + 1):
            payload = self._request(
                method='GET',
                path='issues',
                query={
                    'state': 'opened',
                    'labels': sync_label,
                    'per_page': '100',
                    'page': str(page),
                },
            )
            if not isinstance(payload, list) or not payload:
                break
            issues.extend([item for item in payload if isinstance(item, dict)])
            if len(payload) < 100:
                break
        return issues

    def create_issue(self, *, payload: Mapping[str, object]) -> Dict[str, object]:
        """Create one issue."""
        body = self._payload_for_write(payload)
        return self._request(method='POST', path='issues', body=body)

    def update_issue(self, *, iid: int, payload: Mapping[str, object]) -> Dict[str, object]:
        """Update one issue."""
        body = self._payload_for_write(payload)
        return self._request(method='PUT', path='issues/{0}'.format(iid), body=body)

    def close_issue(self, *, iid: int) -> Dict[str, object]:
        """Close one issue."""
        return self._request(
            method='PUT', path='issues/{0}'.format(iid), body={'state_event': 'close'}
        )

    def _payload_for_write(self, payload: Mapping[str, object]) -> Dict[str, object]:
        """Convert normalized issue payload to GitLab API body."""
        labels = _normalize_labels(payload.get('labels'))
        return {
            'title': str(payload.get('title') or ''),
            'description': str(payload.get('description') or ''),
            'labels': ','.join(labels),
            'due_date': str(payload.get('due_date') or ''),
        }

    def _request(
        self,
        *,
        method: str,
        path: str,
        query: Optional[Mapping[str, str]] = None,
        body: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Execute one GitLab API request."""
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
        request = Request(base, data=payload, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                text = response.read().decode('utf-8', errors='replace')
        except HTTPError as exc:
            detail = exc.read().decode('utf-8', errors='replace')
            message = 'GitLab API request failed: method={0} path={1} status={2} detail={3}'.format(
                method,
                path,
                exc.code,
                detail.strip(),
            )
            raise RuntimeError(message) from exc
        except URLError as exc:
            message = 'GitLab API request failed: method={0} path={1} reason={2}'.format(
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
            message = 'GitLab API response is not valid JSON: method={0} path={1}'.format(
                method,
                path,
            )
            raise RuntimeError(message) from exc


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
