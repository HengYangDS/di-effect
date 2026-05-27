"""MCP service-evidence policy check.

Responsibility: require MCP invocation or smoke evidence for sensitive changed repository surfaces.
Usage: invoked by ``di-effect repo check mcp service-evidence`` and policy gates.
Boundary: event-log inspection only; MCP smoke execution and server state mutation live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.jsonl.load import tail_jsonl_mappings
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_parsed_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_compact_cli_args
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.mcp_services import (
    normalize_changed_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.mcp_services import (
    resolve_required_services,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_effective_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import optional_text
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'MCP service evidence'
_DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.mcp.service-evidence')
_DEFAULT_EVENT_LOG = Path('var/tools/mcp/events.jsonl')
_DEFAULT_EVENT_LOG_TAIL_ROWS = 5000
_DEFAULT_EVENT_LOG_TAIL_BYTES = 200_000
_DEFAULT_MAX_AGE_HOURS = 24.0
_HELP_TOKENS = ('-h', '--help', 'help')
_PROOF_EVENTS = ('mcp_tool_invocation', 'mcp_smoke', 'mcp_gate')
_REFRESHABLE_SERVICES = frozenset(
    (
        'di-effect-control-plane',
        'di-effect-runbook',
        'di-effect-ssot',
        'openspec',
    )
)
_RefreshFn = Callable[[], object]

# ============================================================================
# Public API
# ============================================================================


def load_mcp_event_log(
    path: Path,
    *,
    max_rows: int = _DEFAULT_EVENT_LOG_TAIL_ROWS,
    max_bytes: int = _DEFAULT_EVENT_LOG_TAIL_BYTES,
) -> tuple[dict[str, object], ...]:
    """Load recent valid JSON-object MCP events from a JSONL log path."""
    if not path.is_file():
        return ()
    return tuple(
        tail_jsonl_mappings(
            path,
            max_rows=max_rows,
            max_bytes=max_bytes,
            encoding='utf-8',
            skip_invalid=True,
        )
    )


def collect_service_evidence(
    events: Sequence[Mapping[str, object]],
    required_services: Sequence[str],
    *,
    max_age_hours: float = _DEFAULT_MAX_AGE_HOURS,
) -> dict[str, Mapping[str, object]]:
    """Return the newest acceptable evidence event for each required MCP service."""
    required = _normalize_names(required_services)
    evidence: dict[str, Mapping[str, object]] = {}
    for event in reversed(tuple(events)):
        if not _event_is_acceptable(event, max_age_hours=max_age_hours):
            continue
        for service in required:
            if service in evidence:
                continue
            if _event_proves_service(event, service):
                evidence[service] = event
    return evidence


def refresh_service_evidence(
    root: Path,
    required_services: Sequence[str],
    *,
    event_log: Path | None = None,
    refreshers: Mapping[str, _RefreshFn] | None = None,
) -> tuple[str, ...]:
    """Invoke read-only MCP tools that produce fresh service-evidence events."""
    services = _normalize_names(required_services)
    available = dict(refreshers) if refreshers is not None else {}
    refreshed = []
    for service in services:
        refresh = available.get(service) if refreshers is not None else None
        if refresh is None and service not in _REFRESHABLE_SERVICES:
            continue
        if refresh is not None:
            refresh()
        refreshed.append(service)
    refreshed_services = tuple(refreshed)
    if refreshers is None and refreshed_services:
        _append_refresh_gate_event(root, refreshed_services, event_log=event_log)
    return refreshed_services


# ============================================================================
# Private Helpers
# ============================================================================


def _run(parsed: Mapping[str, object]) -> int:
    root = repo_root()
    paths = _resolve_scope_paths(root, string_sequence(parsed.get('paths')))
    required_services = _resolve_required_service_names(
        paths,
        string_sequence(parsed.get('services')),
    )
    if not required_services:
        return emit_issue_check_outcome(
            CHECK_TITLE,
            issues=(),
            success_detail='no MCP-sensitive changed surfaces',
        )
    event_log = _resolve_event_log_path(root, optional_text(parsed.get('event_log')))
    refreshed_services: tuple[str, ...] = ()
    if bool(parsed.get('refresh')):
        refreshed_services = refresh_service_evidence(
            root,
            required_services,
            event_log=event_log,
        )
    events = load_mcp_event_log(event_log)
    evidence = collect_service_evidence(
        events,
        required_services,
        max_age_hours=float_value(parsed.get('max_age_hours')),
    )
    missing = [service for service in required_services if service not in evidence]
    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[
            ('Event log', format_path(event_log, root, resolve=True)),
            ('Changed paths', len(paths)),
            ('Required services', ', '.join(required_services)),
            ('Refreshed services', ', '.join(refreshed_services) if refreshed_services else '-'),
            ('Accepted event types', ', '.join(_PROOF_EVENTS)),
        ],
        issues=[f'missing acceptable MCP evidence for service: {service}' for service in missing],
        hint=(
            'run with --refresh, run MCP gate/smoke, or invoke the required MCP servers so '
            'var/tools/mcp/events.jsonl records fresh ok=true evidence'
        ),
        success_detail='services={} event_log={}'.format(
            ','.join(required_services),
            format_path(event_log, root, resolve=True),
        ),
    )


def _resolve_scope_paths(root: Path, explicit_paths: Sequence[str]) -> tuple[str, ...]:
    if explicit_paths:
        return tuple(normalize_changed_paths(explicit_paths))
    resolved = resolve_effective_changed_scope_paths(
        root,
        include_untracked=True,
        allow_working_tree_fallback=True,
    )
    if resolved is None:
        return ()
    return tuple(normalize_changed_paths(resolved))


def _resolve_required_service_names(
    paths: Sequence[str],
    explicit_services: Sequence[str],
) -> tuple[str, ...]:
    services = list(resolve_required_services(paths))
    services.extend(explicit_services)
    return _normalize_names(services)


def _normalize_names(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted({str(value or '').strip() for value in values if str(value or '').strip()}))


def _append_refresh_gate_event(
    root: Path,
    refreshed_services: Sequence[str],
    *,
    event_log: Path | None,
) -> None:
    target = event_log if event_log is not None else root / _DEFAULT_EVENT_LOG
    append_jsonl_mapping_path(
        target,
        {
            'event': 'mcp_gate',
            'timestamp_utc': utc_datetime().isoformat(),
            'ok': True,
            'tool': 'service_evidence_refresh',
            'required_servers': tuple(refreshed_services),
            'missing_servers': (),
            'invalid_servers': (),
        },
        ensure_parent=True,
    )


def _event_is_acceptable(event: Mapping[str, object], *, max_age_hours: float) -> bool:
    if not bool(event.get('ok')):
        return False
    if str(event.get('event') or '').strip() not in _PROOF_EVENTS:
        return False
    if max_age_hours <= 0:
        return True
    timestamp = _event_timestamp(event)
    if timestamp is None:
        return False
    return timestamp >= utc_datetime() - timedelta(hours=max_age_hours)


def _event_timestamp(event: Mapping[str, object]) -> datetime | None:
    raw = str(event.get('timestamp_utc') or '').strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _event_proves_service(event: Mapping[str, object], service: str) -> bool:
    event_name = str(event.get('event') or '').strip()
    if event_name == 'mcp_tool_invocation':
        return str(event.get('server') or '').strip() == service
    if event_name == 'mcp_smoke':
        return _smoke_event_proves_service(event, service)
    if event_name == 'mcp_gate':
        return _gate_event_proves_service(event, service)
    return False


def _smoke_event_proves_service(event: Mapping[str, object], service: str) -> bool:
    failed = set(string_sequence(event.get('failed_servers')))
    if service in failed:
        return False
    for item in mapping_sequence(event.get('results')):
        if str(item.get('name') or '').strip() == service and bool(item.get('ok')):
            return True
    return service in set(string_sequence(event.get('servers')))


def _gate_event_proves_service(event: Mapping[str, object], service: str) -> bool:
    required = set(string_sequence(event.get('required_servers')))
    missing = set(string_sequence(event.get('missing_servers')))
    invalid = set(string_sequence(event.get('invalid_servers')))
    return service in required and service not in missing and service not in invalid


def _resolve_event_log_path(root: Path, raw_path: str | None) -> Path:
    if raw_path:
        candidate = Path(raw_path).expanduser()
        return candidate if candidate.is_absolute() else (root / candidate)
    return root / _DEFAULT_EVENT_LOG


def _parse_service_evidence_args(tokens: Sequence[str]) -> object:
    parsed = parse_compact_cli_args(
        tokens,
        flag_options={
            '--any-age': ('max_age_hours', 0.0),
            '--refresh': ('refresh', True),
        },
        value_options={
            '--event-log': 'event_log',
            '--event-log-path': 'event_log',
            '--max-age-hours': 'max_age_hours',
        },
        append_value_options={'--service': 'services'},
        defaults={
            'event_log': None,
            'max_age_hours': _DEFAULT_MAX_AGE_HOURS,
            'refresh': False,
            'services': (),
        },
        allow_positionals=True,
        unsupported_option_message='unexpected argument(s): {option}',
    )
    if parsed.error is not None:
        return parsed.error
    values = dict(parsed.values)
    values['max_age_hours'] = _parse_float(
        str(values.get('max_age_hours')),
        _DEFAULT_MAX_AGE_HOURS,
    )
    values['paths'] = tuple(parsed.positionals)
    return values


def _parse_float(value: str, default: float) -> float:
    try:
        return float(value)
    except ValueError:
        return default


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = _DEFAULT_COMMAND,
) -> int:
    """CLI-compatible command entrypoint."""
    return run_parsed_check_cli(
        CHECK_TITLE,
        argv,
        usage=(
            f'{command_name} [--refresh] [--event-log <path>] '
            '[--max-age-hours <hours> | --any-age] [--service <name>] '
            '[repo-relative-path ...]'
        ),
        description=(
            'Resolve MCP-sensitive changed paths, map them to required services, and require '
            'fresh ok=true MCP tool, smoke, or gate evidence from the canonical event log.'
        ),
        parse_args=_parse_service_evidence_args,
        run_check=_run,
        help_tokens=_HELP_TOKENS,
    )
