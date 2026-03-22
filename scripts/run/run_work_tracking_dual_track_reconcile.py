#!/usr/bin/env python
"""Reconcile work-item state across two providers in dual-track windows.

This script is read-only: it compares provider-adapter task state and writes
one reconciliation report for drift analysis.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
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
from typing import Tuple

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
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_DUAL_TRACK_RECONCILE_JSON
from di_effect_tooling.repo.work_tracking_defaults import default_adapter_provider
from di_effect_tooling.repo.work_tracking_defaults import default_master_provider
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.tasks import load_work_item_state

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_SOURCE_PROVIDER = default_master_provider()
DEFAULT_TARGET_PROVIDER = default_adapter_provider(DEFAULT_SOURCE_PROVIDER)
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT = WORK_TRACKING_DUAL_TRACK_RECONCILE_JSON
DEFAULT_MAX_DIFFS = 200

COMPARE_FIELDS = ('status', 'priority', 'scope', 'title')

YOUTRACK_TOKEN_ENV = 'DI_EFFECT_YOUTRACK_TOKEN'
YOUTRACK_URL_ENV = 'DI_EFFECT_YOUTRACK_URL'
YOUTRACK_MCP_AUTH_ENV = 'YOUTRACK_MCP_AUTH_HEADER'
YOUTRACK_MCP_URL_ENV = 'YOUTRACK_MCP_URL'
PLACEHOLDER_MARKERS = ('__set_me__', 'replace', 'changeme', 'example.com')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Reconcile work-item state across source/target providers.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    source_provider: str = typer.Option(
        DEFAULT_SOURCE_PROVIDER,
        '--source-provider',
        help='Source provider (usually single-master).',
    ),
    target_provider: str = typer.Option(
        DEFAULT_TARGET_PROVIDER,
        '--target-provider',
        help='Target provider (usually adapter-only mirror).',
    ),
    max_diffs: int = typer.Option(
        DEFAULT_MAX_DIFFS,
        '--max-diffs',
        min=1,
        help='Maximum mismatch rows emitted in report.',
    ),
    exit_on_drift: bool = typer.Option(
        False,
        '--exit-on-drift/--allow-drift',
        help='Return non-zero exit when drift is detected.',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT,
        '--output-json',
        help='Reconciliation report output path.',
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
    use_mcp_auth_token_fallback: bool = typer.Option(
        True,
        '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
        help='Fill missing DI_EFFECT_YOUTRACK_TOKEN from YOUTRACK_MCP_AUTH_HEADER Bearer token.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run dual-track reconciliation and write JSON report."""
    args = SimpleNamespace(
        source_provider=source_provider,
        target_provider=target_provider,
        max_diffs=max_diffs,
        exit_on_drift=exit_on_drift,
        output_json=output_json,
        env_file=env_file,
        no_env_file=no_env_file,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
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
    """Execute reconciliation workflow."""
    root = repo_root()
    source_provider = resolve_work_provider_name(str(args.source_provider))
    target_provider = resolve_work_provider_name(str(args.target_provider))
    if source_provider == target_provider:
        raise typer.BadParameter('source-provider and target-provider must be different')
    overlay, overlay_meta = _resolve_env_overlay(root=root, args=args)
    with _temporary_env_overlay(overlay):
        source_state, source_meta = load_work_item_state(source_provider)
        target_state, target_meta = load_work_item_state(target_provider)

    source_error = str(source_meta.get('state_error') or '').strip()
    target_error = str(target_meta.get('state_error') or '').strip()
    comparison = _compare_states(
        source_state=source_state,
        target_state=target_state,
        max_diffs=int(args.max_diffs),
    )
    summary = _build_summary(
        source_provider=source_provider,
        target_provider=target_provider,
        source_total=len(source_state),
        target_total=len(target_state),
        comparison=comparison,
        source_error=source_error,
        target_error=target_error,
    )
    payload = {
        'generated_at': _utc_now(),
        'source_provider': source_provider,
        'target_provider': target_provider,
        'compare_fields': list(COMPARE_FIELDS),
        'inputs': {
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'use_mcp_auth_token_fallback': bool(args.use_mcp_auth_token_fallback),
        },
        'env_overlay': {
            'applied_keys': sorted(overlay.keys()),
            'applied_count': len(overlay),
            **overlay_meta,
        },
        'summary': summary,
        'source': {
            'metadata': source_meta,
            'total_tasks': len(source_state),
        },
        'target': {
            'metadata': target_meta,
            'total_tasks': len(target_state),
        },
        'comparison': comparison,
        'next_actions': _build_next_actions(summary=summary),
    }

    output_path = root / str(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
    )

    emit_line(
        'Dual-track reconcile: status={0} drift_count={1} output={2}'.format(
            str(summary['status']),
            int(summary['drift_count']),
            output_path,
        )
    )
    if source_error or target_error:
        return 1
    if bool(args.exit_on_drift) and int(summary['drift_count']) > 0:
        return 1
    return 0


def _compare_states(
    *,
    source_state: Mapping[str, Mapping[str, object]],
    target_state: Mapping[str, Mapping[str, object]],
    max_diffs: int,
) -> Dict[str, object]:
    """Compare two provider task-state mappings."""
    source_map = _string_key_map(source_state)
    target_map = _string_key_map(target_state)
    source_ids = set(source_map.keys())
    target_ids = set(target_map.keys())
    missing_in_target = sorted(source_ids - target_ids)
    extra_in_target = sorted(target_ids - source_ids)
    mismatches: List[Dict[str, object]] = []
    total_field_mismatch_rows = 0

    for task_id in sorted(source_ids & target_ids):
        source_row = _normalized_row(task_id, source_map.get(task_id, {}))
        target_row = _normalized_row(task_id, target_map.get(task_id, {}))
        diff = _field_diff(source_row=source_row, target_row=target_row)
        if not diff:
            continue
        total_field_mismatch_rows += 1
        if len(mismatches) < max_diffs:
            mismatches.append(
                {
                    'task_id': task_id,
                    'field_differences': diff,
                }
            )

    drift_count = len(missing_in_target) + len(extra_in_target) + total_field_mismatch_rows
    return {
        'missing_in_target': missing_in_target,
        'extra_in_target': extra_in_target,
        'mismatches': mismatches,
        'field_mismatch_total': total_field_mismatch_rows,
        'drift_count': drift_count,
        'truncated': total_field_mismatch_rows > len(mismatches),
    }


def _resolve_env_overlay(
    *,
    root: Path,
    args: SimpleNamespace,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Resolve env overlay for provider adapters and optional fallbacks."""
    overlay: Dict[str, str] = {}
    if not bool(args.no_env_file):
        env_path = (root / str(args.env_file)).resolve()
        loaded = load_env_file(env_path)
        for key, value in loaded.items():
            overlay[str(key)] = str(value)

    token_fallback_applied = False
    url_fallback_applied = False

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
                token_fallback_applied = True

        url_raw = str(overlay.get(YOUTRACK_URL_ENV, os.environ.get(YOUTRACK_URL_ENV, '')) or '')
        if _is_missing_value(url_raw):
            mcp_url = str(
                overlay.get(YOUTRACK_MCP_URL_ENV, os.environ.get(YOUTRACK_MCP_URL_ENV, '')) or ''
            )
            derived = _derive_youtrack_base_url_from_mcp_url(mcp_url)
            if derived:
                overlay[YOUTRACK_URL_ENV] = derived
                url_fallback_applied = True

    return overlay, {
        'token_fallback_applied': token_fallback_applied,
        'url_fallback_applied': url_fallback_applied,
    }


@contextmanager
def _temporary_env_overlay(overlay: Mapping[str, str]) -> Iterator[None]:
    """Apply env overlay for adapter calls and restore afterwards."""
    previous: Dict[str, Optional[str]] = {}
    for key, value in overlay.items():
        previous[key] = os.environ.get(key)
        os.environ[key] = str(value)
    try:
        yield
    finally:
        for key, old in previous.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old


def _normalized_row(task_id: str, row: Mapping[str, object]) -> Dict[str, object]:
    """Normalize one provider row for stable field comparison."""
    return {
        'task_id': task_id,
        'status': str(row.get('status') or '').strip().lower(),
        'scope': str(row.get('scope') or '').strip().lower(),
        'title': str(row.get('title') or '').strip(),
        'priority': _safe_int(row.get('priority')),
    }


def _string_key_map(rows: Mapping[str, Mapping[str, object]]) -> Dict[str, Mapping[str, object]]:
    """Return a mapping keyed by stringified task IDs."""
    output: Dict[str, Mapping[str, object]] = {}
    for key, value in rows.items():
        token = str(key).strip()
        if not token:
            continue
        if isinstance(value, Mapping):
            output[token] = value
        else:
            output[token] = {}
    return output


def _field_diff(
    *,
    source_row: Mapping[str, object],
    target_row: Mapping[str, object],
) -> Dict[str, Dict[str, object]]:
    """Build per-field diff map for one task row."""
    diff: Dict[str, Dict[str, object]] = {}
    for field in COMPARE_FIELDS:
        source_value = source_row.get(field)
        target_value = target_row.get(field)
        if source_value == target_value:
            continue
        diff[field] = {
            'source': source_value,
            'target': target_value,
        }
    return diff


def _build_summary(
    *,
    source_provider: str,
    target_provider: str,
    source_total: int,
    target_total: int,
    comparison: Mapping[str, object],
    source_error: str,
    target_error: str,
) -> Dict[str, object]:
    """Build high-level reconciliation summary."""
    drift_count = int(comparison.get('drift_count') or 0)
    source_missing = len(list(comparison.get('missing_in_target') or []))
    target_extra = len(list(comparison.get('extra_in_target') or []))
    mismatches = len(list(comparison.get('mismatches') or []))
    errors = []
    if source_error:
        errors.append('source_state_error:{0}'.format(source_error))
    if target_error:
        errors.append('target_state_error:{0}'.format(target_error))
    status = 'ok'
    if errors:
        status = 'error'
    elif drift_count > 0:
        status = 'drift'
    return {
        'status': status,
        'source_provider': source_provider,
        'target_provider': target_provider,
        'source_total': source_total,
        'target_total': target_total,
        'source_missing_in_target': source_missing,
        'target_extra_vs_source': target_extra,
        'field_mismatch_count': mismatches,
        'drift_count': drift_count,
        'errors': errors,
    }


def _build_next_actions(*, summary: Mapping[str, object]) -> List[Dict[str, str]]:
    """Build operator actions from reconciliation summary."""
    actions: List[Dict[str, str]] = []
    status = str(summary.get('status') or '')
    if status == 'error':
        actions.append(
            {
                'priority': 'high',
                'action': 'Fix provider adapter state-loading errors and rerun reconcile.',
                'hint': 'Inspect summary.errors and provider metadata.state_error fields.',
            }
        )
        return actions
    if int(summary.get('drift_count') or 0) == 0:
        actions.append(
            {
                'priority': 'info',
                'action': 'No drift detected; keep current dual-track policy.',
                'hint': 'Continue daily reconcile until cutover window closes.',
            }
        )
        return actions
    if int(summary.get('source_missing_in_target') or 0) > 0:
        actions.append(
            {
                'priority': 'high',
                'action': 'Backfill source tasks missing in target provider.',
                'hint': 'Run provider sync apply mode for missing task IDs.',
            }
        )
    if int(summary.get('field_mismatch_count') or 0) > 0:
        actions.append(
            {
                'priority': 'high',
                'action': 'Resolve field mismatches before enabling strict cutover gates.',
                'hint': 'Normalize status/priority/scope/title mapping rules.',
            }
        )
    if int(summary.get('target_extra_vs_source') or 0) > 0:
        actions.append(
            {
                'priority': 'medium',
                'action': 'Review target-only tasks and mark as out-of-band or import to source.',
                'hint': 'Avoid silent lifecycle divergence during dual-track.',
            }
        )
    return actions


def _extract_bearer_token(value: str) -> str:
    """Extract bearer token value from one auth header string."""
    token = str(value or '').strip()
    if not token:
        return ''
    lower = token.lower()
    if lower.startswith('bearer '):
        return token.split(' ', 1)[1].strip()
    return ''


def _derive_youtrack_base_url_from_mcp_url(mcp_url: str) -> str:
    """Derive DI_EFFECT_YOUTRACK_URL from YOUTRACK_MCP_URL when possible."""
    raw = str(mcp_url or '').strip()
    if not raw:
        return ''
    if raw.endswith('/mcp'):
        return raw[:-4]
    return raw


def _is_missing_value(value: str) -> bool:
    """Return whether a value is missing or placeholder-like."""
    token = str(value or '').strip().lower()
    if not token:
        return True
    return any(marker in token for marker in PLACEHOLDER_MARKERS)


def _safe_int(value: object) -> int:
    """Parse integer with stable fallback."""
    try:
        return int(str(value or '').strip())
    except ValueError:
        return 0


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
