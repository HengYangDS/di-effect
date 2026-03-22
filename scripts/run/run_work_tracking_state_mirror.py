#!/usr/bin/env python
"""Mirror task state from a source provider to a target provider."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from contextlib import contextmanager
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterator
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_STATE_MIRROR_REPORT_JSON
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.tasks import create_work_item
from di_effect_tooling.work_tracking.tasks import load_work_item_state
from di_effect_tooling.work_tracking.tasks import transition_work_item
from di_effect_tooling.work_tracking.tasks import update_work_item

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(DEFAULT_SOURCE_PROVIDER)
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_REPORT_JSON = WORK_TRACKING_STATE_MIRROR_REPORT_JSON
DEFAULT_OWNER = 'work-tracking-mirror-bot'

MIRROR_FIELDS = ('title', 'scope', 'priority', 'status')

YOUTRACK_TOKEN_ENV = 'DI_EFFECT_YOUTRACK_TOKEN'
YOUTRACK_URL_ENV = 'DI_EFFECT_YOUTRACK_URL'
YOUTRACK_MCP_AUTH_ENV = 'YOUTRACK_MCP_AUTH_HEADER'
YOUTRACK_MCP_URL_ENV = 'YOUTRACK_MCP_URL'
PLACEHOLDER_MARKERS = ('__set_me__', 'replace', 'changeme', 'example.com')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Mirror task state between work-tracking providers.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    source_provider: str = typer.Option(
        DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider to read from.',
    ),
    target_provider: str = typer.Option(
        DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider to write into.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Apply mirror actions. Without this flag, output a dry-run plan only.',
    ),
    prune_stale: bool = typer.Option(
        False,
        '--prune-stale/--no-prune-stale',
        help='Transition target-only tasks to done status.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path for provider env overlay.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    report_json: str = typer.Option(
        DEFAULT_REPORT_JSON,
        '--report-json',
        help='Output JSON report path.',
    ),
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help='Fill missing DI_EFFECT_YOUTRACK_TOKEN/URL from MCP auth and URL values.',
    ),
    owner: str = typer.Option(
        DEFAULT_OWNER,
        '--owner',
        help='Owner field for created/updated tasks.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run state mirror command."""
    args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        apply=apply,
        prune_stale=prune_stale,
        env_file=env_file,
        no_env_file=no_env_file,
        report_json=report_json,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
        owner=owner,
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
    """Execute mirror planning and optional apply."""
    root = repo_root()
    source_provider = resolve_work_provider_name(str(args.source_provider))
    target_provider = resolve_work_provider_name(str(args.target_provider))
    if source_provider == target_provider:
        raise typer.BadParameter('source-provider and target-provider must be different')

    overlay = _resolve_env_overlay(root=root, args=args)
    with _temporary_env_overlay(overlay):
        source_state, source_meta = load_work_item_state(source_provider)
        target_state, target_meta = load_work_item_state(target_provider)
        state_errors = _collect_state_errors(source_meta=source_meta, target_meta=target_meta)
        if state_errors:
            plan = []
            actions = [
                {
                    'action': 'load-state',
                    'task_id': '',
                    'status': 'failed',
                    'message': message,
                }
                for message in state_errors
            ]
        else:
            plan = _build_plan(
                source_provider=source_provider,
                target_provider=target_provider,
                source_state=source_state,
                target_state=target_state,
                prune_stale=bool(args.prune_stale),
            )
            actions = _apply_plan(
                plan=plan,
                apply=bool(args.apply),
                target_provider=target_provider,
                owner=str(args.owner),
            )
    failed = [item for item in actions if str(item.get('status')) == 'failed']
    action_counts = _count_actions(plan)
    report = {
        'generated_at': _utc_now(),
        'source_provider': source_provider,
        'target_provider': target_provider,
        'apply': bool(args.apply),
        'prune_stale': bool(args.prune_stale),
        'mirror_fields': list(MIRROR_FIELDS),
        'inputs': {
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'owner': str(args.owner),
            'report_json': str(args.report_json),
        },
        'source': {
            'count': len(source_state),
            'metadata': source_meta,
        },
        'target': {
            'count': len(target_state),
            'metadata': target_meta,
        },
        'metrics': {
            'planned_actions': len(plan),
            'executed_actions': len(actions),
            'failed_actions': len(failed),
            'state_error_count': len(state_errors),
            'action_counts': action_counts,
        },
        'state_errors': state_errors,
        'plan': plan,
        'actions': actions,
    }
    report_path = root / str(args.report_json)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    emit_line(
        'Work-tracking mirror: source={0} target={1} planned={2} failed={3} mode={4} report={5}'.format(
            source_provider,
            target_provider,
            len(plan),
            len(failed),
            'apply' if bool(args.apply) else 'dry-run',
            report_path,
        )
    )
    return 1 if failed else 0


def _collect_state_errors(
    *,
    source_meta: Mapping[str, object],
    target_meta: Mapping[str, object],
) -> List[str]:
    """Collect structured state-load errors from source/target metadata."""
    errors: List[str] = []
    source_error = str(source_meta.get('state_error') or '').strip()
    if source_error:
        errors.append('source provider state load failed: {0}'.format(source_error))
    target_error = str(target_meta.get('state_error') or '').strip()
    if target_error:
        errors.append('target provider state load failed: {0}'.format(target_error))
    return errors


def _count_actions(plan: List[Dict[str, object]]) -> Dict[str, int]:
    """Count planned action types for report summaries."""
    counts: Dict[str, int] = {}
    for item in plan:
        action = str(item.get('action') or '').strip().lower()
        if not action:
            continue
        counts[action] = int(counts.get(action, 0)) + 1
    return counts


def _build_plan(
    *,
    source_provider: str,
    target_provider: str,
    source_state: Mapping[str, Mapping[str, object]],
    target_state: Mapping[str, Mapping[str, object]],
    prune_stale: bool,
) -> List[Dict[str, object]]:
    """Build a normalized mirror action plan."""
    source_map = _string_key_map(source_state)
    target_map = _string_key_map(target_state)
    actions: List[Dict[str, object]] = []

    source_ids = sorted(source_map.keys())
    target_ids = sorted(target_map.keys())
    source_set = set(source_ids)
    target_set = set(target_ids)

    for task_id in source_ids:
        source_row = _normalized_row(task_id, source_map.get(task_id, {}))
        target_row = _normalized_row(task_id, target_map.get(task_id, {}))
        if task_id not in target_set:
            actions.append(
                {
                    'action': 'create',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                }
            )
            continue
        field_diff = _field_diff(source_row=source_row, target_row=target_row)
        if any(item in field_diff for item in ('title', 'scope', 'priority')):
            actions.append(
                {
                    'action': 'update',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                    'field_diff': field_diff,
                }
            )
        if 'status' in field_diff:
            actions.append(
                {
                    'action': 'transition',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                    'field_diff': field_diff,
                }
            )

    if prune_stale:
        for task_id in sorted(target_set - source_set):
            target_row = _normalized_row(task_id, target_map.get(task_id, {}))
            actions.append(
                {
                    'action': 'close-stale',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': target_row,
                }
            )
    return actions


def _apply_plan(
    *,
    plan: List[Dict[str, object]],
    apply: bool,
    target_provider: str,
    owner: str,
) -> List[Dict[str, object]]:
    """Apply or preview one mirror plan."""
    actions: List[Dict[str, object]] = []
    for item in plan:
        action = str(item.get('action') or '')
        task_id = str(item.get('task_id') or '')
        payload = item.get('payload')
        normalized = payload if isinstance(payload, dict) else {}
        if not apply:
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'planned',
                    'message': '',
                }
            )
            continue
        try:
            request = _build_task_payload(
                task_id=task_id,
                row=normalized,
                owner=owner,
                action=action,
            )
            if action == 'create':
                result = create_work_item(request, provider=target_provider)
            elif action == 'update':
                result = update_work_item(request, provider=target_provider)
            else:
                result = transition_work_item(request, provider=target_provider)
            ok = int(result) == 0
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'ok' if ok else 'failed',
                    'message': '',
                }
            )
        except (ValueError, RuntimeError) as exc:
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'failed',
                    'message': str(exc),
                }
            )
    return actions


def _build_task_payload(
    *,
    task_id: str,
    row: Mapping[str, object],
    owner: str,
    action: str,
) -> SimpleNamespace:
    """Build task operation payload from one normalized state row."""
    status = str(row.get('status') or 'next').strip().lower() or 'next'
    if action == 'close-stale':
        status = 'done'
    title = str(row.get('title') or '').strip() or task_id
    scope = str(row.get('scope') or '').strip() or 'work-tracking-sync'
    priority = _safe_positive_int(row.get('priority'), default=2)
    reason = 'mirror {0} for task {1}'.format(action, task_id)
    return SimpleNamespace(
        task_id=task_id,
        title=title,
        status=status,
        scope=scope,
        owner=str(owner or DEFAULT_OWNER),
        goal='Mirror task state across providers.',
        acceptance=['Source and target providers have aligned lifecycle fields.'],
        risk_budget='low',
        commit_type='chore',
        priority=priority,
        files='',
        reason=reason,
        agent='work-tracking-mirror-bot',
    )


def _field_diff(
    *,
    source_row: Mapping[str, object],
    target_row: Mapping[str, object],
) -> Dict[str, Dict[str, object]]:
    """Compute source/target field diff for mirror fields."""
    diff: Dict[str, Dict[str, object]] = {}
    for field in MIRROR_FIELDS:
        source_value = source_row.get(field)
        target_value = target_row.get(field)
        if source_value != target_value:
            diff[field] = {
                'source': source_value,
                'target': target_value,
            }
    return diff


def _normalized_row(task_id: str, raw: Mapping[str, object]) -> Dict[str, object]:
    """Normalize one state row for planning."""
    title = str(raw.get('title') or '').strip()
    scope = str(raw.get('scope') or '').strip()
    status = str(raw.get('status') or '').strip().lower() or 'next'
    priority = _safe_positive_int(raw.get('priority'), default=0)
    return {
        'task_id': task_id,
        'title': title,
        'scope': scope,
        'status': status,
        'priority': priority,
    }


def _string_key_map(rows: Mapping[str, Mapping[str, object]]) -> Dict[str, Dict[str, object]]:
    """Normalize a mapping to string keys and dict values."""
    normalized: Dict[str, Dict[str, object]] = {}
    for key, value in rows.items():
        task_id = str(key).strip()
        if not task_id:
            continue
        row = value if isinstance(value, dict) else {}
        normalized[task_id] = dict(row)
    return normalized


def _safe_positive_int(raw: object, *, default: int) -> int:
    """Parse one positive integer with fallback."""
    try:
        value = int(str(raw or '').strip())
    except ValueError:
        return default
    if value < 1:
        return default
    return value


def _resolve_env_overlay(*, root: Path, args: SimpleNamespace) -> Dict[str, str]:
    """Resolve env overlay from optional dotenv file."""
    overlay: Dict[str, str] = {}
    if bool(args.no_env_file):
        return overlay
    env_path = (root / str(args.env_file)).resolve()
    loaded = load_env_file(env_path)
    for key, value in loaded.items():
        overlay[str(key)] = str(value)
    if bool(args.use_mcp_auth_token_fallback):
        token_raw = str(
            overlay.get(YOUTRACK_TOKEN_ENV, os.environ.get(YOUTRACK_TOKEN_ENV, '')) or ''
        )
        if _is_missing_value(token_raw):
            auth_raw = str(
                overlay.get(YOUTRACK_MCP_AUTH_ENV, os.environ.get(YOUTRACK_MCP_AUTH_ENV, '')) or ''
            )
            token = _extract_bearer_token(auth_raw)
            if token:
                overlay[YOUTRACK_TOKEN_ENV] = token

        url_raw = str(overlay.get(YOUTRACK_URL_ENV, os.environ.get(YOUTRACK_URL_ENV, '')) or '')
        if _is_missing_value(url_raw):
            mcp_url = str(
                overlay.get(YOUTRACK_MCP_URL_ENV, os.environ.get(YOUTRACK_MCP_URL_ENV, '')) or ''
            )
            derived = _derive_youtrack_base_url_from_mcp_url(mcp_url)
            if derived:
                overlay[YOUTRACK_URL_ENV] = derived
    return overlay


@contextmanager
def _temporary_env_overlay(overlay: Mapping[str, str]) -> Iterator[None]:
    """Apply env overlay and restore original values after execution."""
    previous: Dict[str, Optional[str]] = {}
    for key, value in overlay.items():
        previous[key] = os.environ.get(key)
        os.environ[key] = str(value)
    try:
        yield
    finally:
        for key, old_value in previous.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _is_missing_value(raw: str) -> bool:
    """Return whether value is empty or placeholder."""
    token = str(raw or '').strip().lower()
    if not token:
        return True
    return any(marker in token for marker in PLACEHOLDER_MARKERS)


def _extract_bearer_token(raw: str) -> str:
    """Extract bearer token from Authorization header."""
    text = str(raw or '').strip()
    if not text:
        return ''
    if text.lower().startswith('bearer '):
        return text[7:].strip()
    return text


def _derive_youtrack_base_url_from_mcp_url(raw: str) -> str:
    """Derive YouTrack base URL from MCP endpoint URL."""
    text = str(raw or '').strip()
    if not text:
        return ''
    match = re.match(r'^(https?://[^/]+)', text)
    if not match:
        return ''
    return str(match.group(1))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
