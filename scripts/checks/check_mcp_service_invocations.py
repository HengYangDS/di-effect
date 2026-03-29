#!/usr/bin/env python
"""Require MCP/service invocation evidence for sensitive repository surfaces.

Exit codes:
  0: evidence present (or no sensitive scope changed)
  1: required evidence missing
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_compat.datetime import datetime_fromisoformat
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_EVENT_LOG = 'var/tools/mcp/events.jsonl'
DEFAULT_MAX_AGE_HOURS = 24
MAX_AGE_ENV = 'DI_EFFECT_MCP_EVENT_MAX_AGE_HOURS'
EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
BYPASS_ENV = 'DI_EFFECT_ALLOW_MCP_SERVICE_BYPASS'
BYPASS_REASON_ENV = 'DI_EFFECT_MCP_SERVICE_BYPASS_REASON'

_SERVICE_EXPANSIONS = {
    'mcp-core': ('di-effect-ssot', 'di-effect-runbook', 'di-effect-agents', 'openspec'),
}
_SENSITIVE_RULES = (
    {
        'service': 'openspec',
        'prefixes': (
            'openspec/',
            'scripts/run/run_spec_toolchain_probe.py',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py',
            'docs/guides/reference/spec-workflow.md',
        ),
    },
    {
        'service': 'mcp-core',
        'prefixes': (
            '.config/tooling/mcp/',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
            'tools/mcp/',
        ),
    },
    {
        'service': 'youtrack',
        'prefixes': (
            'tools/youtrack/',
            'scripts/run/run_youtrack_',
            'scripts/run/run_work_tracking_',
            'scripts/checks/check_work_tracking_control_plane_lock.py',
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/',
        ),
    },
)

# ============================================================================
# Helpers
# ============================================================================


def _normalize_paths(paths: Iterable[str]) -> List[str]:
    """Normalize changed-file paths."""
    return [normalize_slash_path(path).lstrip('./') for path in paths]


def _format_service_list(services: Sequence[str]) -> str:
    """Return one stable comma-separated service list."""
    return ', '.join(str(service) for service in services)


def _required_services(paths: Sequence[str]) -> List[str]:
    """Resolve required services from changed-file paths."""
    requested: Set[str] = set()
    for path in paths:
        for rule in _SENSITIVE_RULES:
            prefixes = tuple(str(item) for item in rule.get('prefixes', ()))
            if path.startswith(prefixes):
                requested.add(str(rule['service']))
    expanded: Set[str] = set()
    for name in sorted(requested):
        aliases = _SERVICE_EXPANSIONS.get(name)
        if aliases:
            expanded.update(str(item) for item in aliases)
        else:
            expanded.add(name)
    return sorted(expanded)


def _event_services(name: str) -> Set[str]:
    """Return accepted event service names for one logical service."""
    return {name}


def _parse_timestamp(raw: object) -> Optional[datetime]:
    """Parse event timestamp."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        parsed = datetime_fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _resolve_max_age_hours() -> int:
    """Resolve max acceptable evidence age in hours."""
    raw = str(os.environ.get(MAX_AGE_ENV, '') or '').strip()
    if not raw:
        return DEFAULT_MAX_AGE_HOURS
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_MAX_AGE_HOURS
    return value if value > 0 else DEFAULT_MAX_AGE_HOURS


def _resolve_event_log_path(root: Path) -> Path:
    """Resolve MCP event log path with optional explicit override."""
    raw = str(os.environ.get(EVENT_LOG_PATH_ENV, '') or '').strip()
    if not raw:
        return (root / DEFAULT_EVENT_LOG).resolve()
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()


def _load_recent_events(path: Path, *, max_age_hours: int) -> List[Dict[str, object]]:
    """Load and filter recent MCP event records."""
    if not path.exists():
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    events: List[Dict[str, object]] = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        text = raw.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        timestamp = _parse_timestamp(payload.get('timestamp_utc'))
        if timestamp is None or timestamp < cutoff:
            continue
        events.append(payload)
    return events


def _event_has_service_evidence(event: Dict[str, object], service: str) -> bool:
    """Return whether one event confirms service invocation/readiness."""
    accepted = _event_services(service)
    kind = str(event.get('event', '') or '')

    if kind == 'mcp_tool_invocation':
        server = str(event.get('server', '') or '')
        ok = bool(event.get('ok', False))
        return ok and server in accepted

    if kind == 'mcp_smoke':
        rows = event.get('results')
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get('name', '') or '')
                ok = bool(row.get('ok', False))
                if ok and name in accepted:
                    return True
        servers = event.get('servers')
        failed = event.get('failed_servers')
        if isinstance(servers, list):
            failed_names = {
                str(item) for item in failed if isinstance(failed, list) and isinstance(item, str)
            }
            for name in servers:
                if isinstance(name, str) and name in accepted and name not in failed_names:
                    return True
        return False

    if kind == 'mcp_gate':
        if not bool(event.get('ok', False)):
            return False
        required = event.get('required_servers')
        if isinstance(required, list):
            for item in required:
                if isinstance(item, str) and item in accepted:
                    return True
        return False

    return False


def _missing_services(required: Sequence[str], events: Sequence[Dict[str, object]]) -> List[str]:
    """Return required services with no evidence."""
    missing: List[str] = []
    for service in required:
        if any(_event_has_service_evidence(event, service) for event in events):
            continue
        missing.append(service)
    return missing


def _is_bypass_enabled() -> bool:
    """Return whether break-glass bypass is enabled."""
    raw = str(os.environ.get(BYPASS_ENV, '') or '').strip().lower()
    return raw in {'1', 'true', 'yes', 'on'}


def _bypass_reason() -> str:
    """Return normalized bypass reason text."""
    return str(os.environ.get(BYPASS_REASON_ENV, '') or '').strip()


def _suggest_smoke_command(services: Sequence[str]) -> str:
    """Return one smoke command for missing services."""
    return 'python -m di_effect_tooling.mcp smoke --use-ai-config --servers {0}'.format(
        ','.join(services)
    )


def _missing_service_issues(
    missing_services: Sequence[str],
    *,
    event_log_path: str,
    max_age_hours: int,
) -> List[str]:
    """Return human-facing issues for services with missing evidence."""
    return [
        '{0}: no recent evidence found in {1} within {2} hour(s)'.format(
            service,
            event_log_path,
            max_age_hours,
        )
        for service in missing_services
    ]


def _append_event(path: Path, payload: Dict[str, object]) -> None:
    """Append one machine-readable event payload to JSONL log."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + '\n')


def _emit_bypass_audit_event(
    *,
    events_path: Path,
    changed_paths: Sequence[str],
    required_services: Sequence[str],
    missing_services: Sequence[str],
    reason: str,
) -> None:
    """Persist break-glass bypass evidence for post-hoc audit."""
    payload: Dict[str, object] = {
        'event': 'mcp_evidence_bypass',
        'timestamp_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'reason': reason,
        'bypass_env': BYPASS_ENV,
        'required_services': list(required_services),
        'missing_services': list(missing_services),
        'changed_paths': list(changed_paths),
    }
    _append_event(events_path, payload)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    title = 'MCP/service invocation evidence'
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        emit_check_error(title, reason='unable to resolve changed files from git')
        return 2
    if not changed:
        emit_check_skip(title, reason='no changed files')
        return 0

    normalized = _normalize_paths(changed)
    required = _required_services(normalized)
    if not required:
        emit_check_skip(title, reason='no MCP-sensitive service changes')
        return 0

    max_age = _resolve_max_age_hours()
    events_path = _resolve_event_log_path(root)
    events_path_label = format_path(events_path, root)
    events = _load_recent_events(events_path, max_age_hours=max_age)
    missing = _missing_services(required, events)
    if not missing:
        emit_check_success(
            title,
            detail='verified services: {0}'.format(_format_service_list(required)),
        )
        return 0

    if _is_bypass_enabled():
        reason = _bypass_reason()
        if not reason:
            emit_check_error(
                title,
                reason='break-glass requested via {0}=1 but {1} is empty'.format(
                    BYPASS_ENV,
                    BYPASS_REASON_ENV,
                ),
            )
            return 2
        audit_status = 'audit event appended to {0}'.format(events_path_label)
        try:
            _emit_bypass_audit_event(
                events_path=events_path,
                changed_paths=normalized,
                required_services=required,
                missing_services=missing,
                reason=reason,
            )
        except OSError as exc:
            emit_check_notice(
                title,
                notice='failed to write bypass audit event to {0}: {1}'.format(
                    events_path_label,
                    exc,
                ),
            )
            audit_status = 'audit event could not be written to {0}'.format(events_path_label)
        emit_check_notice(
            title,
            notice=('break-glass bypass enabled for missing services {0}; {1}; reason: {2}').format(
                _format_service_list(missing),
                audit_status,
                reason,
            ),
        )
        return 0

    emit_check_failure_report(
        title,
        rows=[
            ('Changed files', len(normalized)),
            ('Required services', _format_service_list(required)),
            ('Event log', events_path_label),
            ('Max evidence age (hours)', max_age),
        ],
        issues=_missing_service_issues(
            missing,
            event_log_path=events_path_label,
            max_age_hours=max_age,
        ),
        hint=('{0}; set {1}=1 with {2} only for emergency bypass').format(
            _suggest_smoke_command(missing),
            BYPASS_ENV,
            BYPASS_REASON_ENV,
        ),
        issue_title='Missing evidence',
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
