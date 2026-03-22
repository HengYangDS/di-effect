#!/usr/bin/env python
"""Run a local-first YouTrack channel proof-of-concept report.

The report validates:
1. Work-tracking provider lock semantics for YouTrack in different modes.
2. MCP profile/gate expectations for YouTrack-enabled profiles.
3. Optional live endpoint probes for YouTrack REST and MCP URLs.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_YOUTRACK_CHANNEL_POC_JSON
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_PROFILE = 'agentic-team'
DEFAULT_STAGE = 'plan'
DEFAULT_PROVIDER = 'youtrack'
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT = WORK_TRACKING_YOUTRACK_CHANNEL_POC_JSON
REPORT_SCHEMA_VERSION = 2

YOUTRACK_TOKEN_ENV = 'DI_EFFECT_YOUTRACK_TOKEN'
YOUTRACK_URL_ENV = 'DI_EFFECT_YOUTRACK_URL'
YOUTRACK_MCP_AUTH_ENV = 'YOUTRACK_MCP_AUTH_HEADER'
YOUTRACK_MCP_URL_ENV = 'YOUTRACK_MCP_URL'

YOUTRACK_REQUIRED_ENV = (
    YOUTRACK_URL_ENV,
    YOUTRACK_TOKEN_ENV,
    'DI_EFFECT_YOUTRACK_PROJECT',
)

YOUTRACK_MCP_ENV = (
    YOUTRACK_MCP_URL_ENV,
    YOUTRACK_MCP_AUTH_ENV,
)

PLACEHOLDER_MARKERS = (
    '__set_me__',
    'replace_with',
    'example.com',
    'changeme',
    '<token>',
    'your_',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run local-first YouTrack work-tracking channel proof-of-concept.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = typer.Option(
        DEFAULT_PROFILE,
        '--profile',
        help='MCP profile to validate.',
    ),
    stage: str = typer.Option(
        DEFAULT_STAGE,
        '--stage',
        help='MCP stage to inspect (plan/edit/validate/release).',
    ),
    provider: str = typer.Option(
        DEFAULT_PROVIDER,
        '--provider',
        help='Work-tracking provider under evaluation.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path used to overlay runtime env values.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip loading env file overlay and use process env only.',
    ),
    check_live: bool = typer.Option(
        True,
        '--check-live/--no-check-live',
        help='Probe YouTrack REST and MCP endpoints.',
    ),
    timeout_seconds: int = typer.Option(
        6,
        '--timeout-seconds',
        help='HTTP timeout for live probes.',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT,
        '--output-json',
        help='Output JSON report path.',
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
    """Run proof-of-concept checks and write JSON report."""
    args = SimpleNamespace(
        profile=profile,
        stage=stage,
        provider=provider,
        env_file=env_file,
        no_env_file=no_env_file,
        check_live=check_live,
        timeout_seconds=timeout_seconds,
        output_json=output_json,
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
    """Execute PoC checks and persist report payload."""
    if int(args.timeout_seconds) < 1:
        raise typer.BadParameter('timeout-seconds must be >= 1')
    root = repo_root()
    env, env_overlay = _resolve_env_overlay(root=root, args=args)
    assembly = load_mcp_assembly(root=root)
    canonical = assembly.canonical_profile(str(args.profile))
    provider_selection = assembly.profile_provider_selection(canonical)
    required_servers = assembly.resolve_gate_required_servers(
        profile=canonical,
        stage=str(args.stage),
    )

    provider_modes = _resolve_provider_modes(
        provider=str(args.provider),
        env=env,
    )
    env_status = _build_env_status(env)
    live = _run_live_probes(
        env=env, timeout_seconds=int(args.timeout_seconds), check_live=bool(args.check_live)
    )
    verdict = _build_verdict(
        provider_modes=provider_modes,
        profile_selection=provider_selection,
        required_servers=required_servers,
        live=live,
        check_live=bool(args.check_live),
    )
    summary = _build_summary(
        provider=str(args.provider),
        profile=canonical,
        stage=str(args.stage),
        profile_selection=provider_selection,
        provider_modes=provider_modes,
        verdict=verdict,
    )
    diagnostics = _build_diagnostics(
        env_status=env_status,
        mcp_profile={
            'provider_selection': provider_selection,
            'required_servers': required_servers,
            'requires_youtrack_server': 'youtrack' in required_servers,
        },
        provider_modes=provider_modes,
        live_probes=live,
    )
    next_actions = _build_next_actions(
        verdict=verdict,
        env_status=env_status,
        provider_modes=provider_modes,
        profile_selection=provider_selection,
        required_servers=required_servers,
        live=live,
        check_live=bool(args.check_live),
    )

    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': _utc_now(),
        'profile': canonical,
        'stage': str(args.stage),
        'provider': str(args.provider),
        'inputs': {
            'env_file': str(args.env_file),
            'no_env_file': bool(args.no_env_file),
            'check_live': bool(args.check_live),
            'timeout_seconds': int(args.timeout_seconds),
            'use_mcp_auth_token_fallback': bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
        },
        'env_overlay': env_overlay,
        'env_status': env_status,
        'mcp_profile': {
            'provider_selection': provider_selection,
            'required_servers': required_servers,
            'requires_youtrack_server': 'youtrack' in required_servers,
        },
        'provider_modes': provider_modes,
        'live_probes': live,
        'verdict': verdict,
        'summary': summary,
        'diagnostics': diagnostics,
        'next_actions': next_actions,
    }

    output_path = root / str(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
    )

    emit_line(
        'YouTrack PoC: status={0} blockers={1} output={2}'.format(
            'pass' if verdict['ok'] else 'blocked',
            len(verdict['blockers']),
            output_path,
        )
    )
    if verdict['ok']:
        return 0
    return 1


def _resolve_env_overlay(
    *, root: Path, args: SimpleNamespace
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load process env and optional dotenv overlay into one mapping."""
    env = {key: str(value) for key, value in os.environ.items()}
    if not bool(args.no_env_file):
        env_file = (root / str(args.env_file)).resolve()
        loaded = load_env_file(env_file)
        for key, value in loaded.items():
            env[str(key)] = str(value)

    token_fallback_applied = False
    url_fallback_applied = False
    if bool(getattr(args, 'use_mcp_auth_token_fallback', True)):
        token_raw = str(env.get(YOUTRACK_TOKEN_ENV, '') or '')
        if _is_placeholder(token_raw):
            auth_raw = str(env.get(YOUTRACK_MCP_AUTH_ENV, '') or '')
            token = _extract_bearer_token(auth_raw)
            if token:
                env[YOUTRACK_TOKEN_ENV] = token
                token_fallback_applied = True

        url_raw = str(env.get(YOUTRACK_URL_ENV, '') or '')
        if _is_placeholder(url_raw):
            mcp_url = str(env.get(YOUTRACK_MCP_URL_ENV, '') or '')
            derived = _derive_youtrack_base_url_from_mcp_url(mcp_url)
            if derived:
                env[YOUTRACK_URL_ENV] = derived
                url_fallback_applied = True

    return env, {
        'token_fallback_applied': token_fallback_applied,
        'url_fallback_applied': url_fallback_applied,
    }


def _build_env_status(env: Mapping[str, str]) -> Dict[str, object]:
    """Build redacted environment readiness status for YouTrack channels."""
    required = {}
    for key in YOUTRACK_REQUIRED_ENV + YOUTRACK_MCP_ENV:
        raw = str(env.get(key, '') or '')
        required[key] = {
            'present': bool(raw.strip()),
            'placeholder': _is_placeholder(raw),
            'valid': bool(raw.strip()) and not _is_placeholder(raw),
            'preview': _redact_value(key, raw),
        }
    ready_required = all(bool(required[key]['valid']) for key in YOUTRACK_REQUIRED_ENV)
    ready_mcp = all(bool(required[key]['valid']) for key in YOUTRACK_MCP_ENV)
    return {
        'required_env': required,
        'youtrack_required_ready': ready_required,
        'youtrack_mcp_ready': ready_mcp,
    }


def _resolve_provider_modes(
    *, provider: str, env: Mapping[str, str]
) -> Dict[str, Dict[str, object]]:
    """Evaluate provider lock status under strict/adapter/local-first modes."""
    strict = resolve_control_plane_lock_status(
        provider,
        allow_adapter_mode=False,
        enforce_single_master=True,
        environ=env,
    )
    adapter = resolve_control_plane_lock_status(
        provider,
        allow_adapter_mode=True,
        enforce_single_master=True,
        environ=env,
    )
    local_first = resolve_control_plane_lock_status(
        provider,
        allow_adapter_mode=True,
        enforce_single_master=False,
        environ=env,
    )
    return {
        'strict_single_master': _normalize_provider_payload(strict),
        'adapter_mode': _normalize_provider_payload(adapter),
        'local_first': _normalize_provider_payload(local_first),
    }


def _normalize_provider_payload(payload: Mapping[str, object]) -> Dict[str, object]:
    """Return a stable provider payload subset."""
    return {
        'provider': str(payload.get('provider') or ''),
        'single_master_provider': str(payload.get('single_master_provider') or ''),
        'adapter_only': bool(payload.get('adapter_only')),
        'authoritative_provider': bool(payload.get('authoritative_provider')),
        'ready': bool(payload.get('ready')),
        'allowed_in_current_mode': bool(payload.get('allowed_in_current_mode')),
        'control_plane_locked': bool(payload.get('control_plane_locked')),
        'missing_env': list(payload.get('missing_env') or []),
        'violations': list(payload.get('violations') or []),
    }


def _run_live_probes(
    *,
    env: Mapping[str, str],
    timeout_seconds: int,
    check_live: bool,
) -> Dict[str, object]:
    """Run optional live probes for YouTrack REST and MCP endpoints."""
    if not check_live:
        return {
            'enabled': False,
            'mcp_probe': {'ok': False, 'skipped': True, 'reason': 'check-live disabled'},
            'rest_probe': {'ok': False, 'skipped': True, 'reason': 'check-live disabled'},
        }
    return {
        'enabled': True,
        'mcp_probe': _probe_mcp_endpoint(env=env, timeout_seconds=timeout_seconds),
        'rest_probe': _probe_rest_projects(env=env, timeout_seconds=timeout_seconds),
    }


def _probe_mcp_endpoint(*, env: Mapping[str, str], timeout_seconds: int) -> Dict[str, object]:
    """Probe YOUTRACK_MCP_URL reachability."""
    url = str(env.get('YOUTRACK_MCP_URL') or '').strip()
    auth_header = str(env.get('YOUTRACK_MCP_AUTH_HEADER') or '').strip()
    if not url:
        return {'ok': False, 'skipped': True, 'reason': 'YOUTRACK_MCP_URL missing'}
    headers: Dict[str, str] = {}
    if auth_header:
        headers['Authorization'] = auth_header
    return _probe_url(url=url, headers=headers, timeout_seconds=timeout_seconds)


def _probe_rest_projects(*, env: Mapping[str, str], timeout_seconds: int) -> Dict[str, object]:
    """Probe YouTrack REST API projects endpoint."""
    base = str(env.get('DI_EFFECT_YOUTRACK_URL') or '').strip()
    token = str(env.get('DI_EFFECT_YOUTRACK_TOKEN') or '').strip()
    if not base:
        return {'ok': False, 'skipped': True, 'reason': 'DI_EFFECT_YOUTRACK_URL missing'}
    endpoint = base.rstrip('/') + '/api/admin/projects?fields=id,name,shortName'
    headers: Dict[str, str] = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer {0}'.format(token)
    return _probe_url(url=endpoint, headers=headers, timeout_seconds=timeout_seconds)


def _probe_url(*, url: str, headers: Mapping[str, str], timeout_seconds: int) -> Dict[str, object]:
    """Probe one HTTP endpoint and capture sanitized diagnostics."""
    request = Request(url, headers=dict(headers), method='GET')
    host = _safe_host(url)
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            body = response.read(2048)
            parsed_count = _try_parse_json_count(body)
            return {
                'ok': True,
                'reachable': True,
                'status': int(getattr(response, 'status', 200) or 200),
                'host': host,
                'json_items': parsed_count,
            }
    except HTTPError as exc:
        body = b''
        try:
            body = exc.read(2048)
        except OSError:
            body = b''
        parsed_count = _try_parse_json_count(body)
        # HTTP status still proves network/channel reachability.
        return {
            'ok': True,
            'reachable': True,
            'status': int(exc.code),
            'host': host,
            'json_items': parsed_count,
            'http_error': str(exc.code),
        }
    except URLError as exc:
        return {
            'ok': False,
            'reachable': False,
            'host': host,
            'error': str(exc.reason),
        }
    except OSError as exc:
        return {
            'ok': False,
            'reachable': False,
            'host': host,
            'error': str(exc),
        }


def _try_parse_json_count(raw: bytes) -> Optional[int]:
    """Parse JSON list length from response payload when possible."""
    if not raw:
        return None
    try:
        payload = json.loads(raw.decode('utf-8', errors='ignore'))
    except ValueError:
        return None
    if isinstance(payload, list):
        return len(payload)
    return None


def _build_verdict(
    *,
    provider_modes: Mapping[str, Mapping[str, object]],
    profile_selection: Mapping[str, str],
    required_servers: List[str],
    live: Mapping[str, object],
    check_live: bool,
) -> Dict[str, object]:
    """Build high-level verdict and blockers."""
    blockers: List[str] = []
    notes: List[str] = []

    selected_work_tracking = str(profile_selection.get('work_tracking') or '')
    if selected_work_tracking != 'youtrack':
        blockers.append(
            'profile work_tracking provider is not youtrack: {0}'.format(
                selected_work_tracking or 'none'
            )
        )

    if 'youtrack' not in required_servers:
        blockers.append('MCP gate requirement does not include youtrack server')

    local_first = provider_modes.get('local_first', {})
    if not bool(local_first.get('allowed_in_current_mode')):
        blockers.append('local-first provider mode is not allowed')
    if not bool(local_first.get('ready')):
        blockers.append(
            'youtrack required env is not ready: missing={0}'.format(
                ','.join(str(item) for item in list(local_first.get('missing_env') or []))
            )
        )

    if check_live:
        mcp_probe = live.get('mcp_probe', {})
        rest_probe = live.get('rest_probe', {})
        if not bool(mcp_probe.get('ok')):
            blockers.append('YOUTRACK_MCP_URL probe failed')
        if not bool(rest_probe.get('ok')):
            blockers.append('DI_EFFECT_YOUTRACK_URL REST probe failed')
        if bool(mcp_probe.get('ok')):
            notes.append('MCP endpoint is reachable')
        if bool(rest_probe.get('ok')):
            notes.append('REST endpoint is reachable')
    else:
        notes.append('live probes disabled')

    return {
        'ok': not blockers,
        'blockers': blockers,
        'notes': notes,
    }


def _build_summary(
    *,
    provider: str,
    profile: str,
    stage: str,
    profile_selection: Mapping[str, str],
    provider_modes: Mapping[str, Mapping[str, object]],
    verdict: Mapping[str, object],
) -> Dict[str, object]:
    """Build compact top-level summary for quick operator reading."""
    strict = provider_modes.get('strict_single_master', {})
    adapter = provider_modes.get('adapter_mode', {})
    local_first = provider_modes.get('local_first', {})
    return {
        'status': 'pass' if bool(verdict.get('ok')) else 'blocked',
        'blocker_count': len(list(verdict.get('blockers') or [])),
        'provider': provider,
        'profile': profile,
        'stage': stage,
        'selected_work_tracking_provider': str(profile_selection.get('work_tracking') or ''),
        'mode_status': {
            'strict_single_master_allowed': bool(strict.get('allowed_in_current_mode')),
            'adapter_mode_allowed': bool(adapter.get('allowed_in_current_mode')),
            'local_first_allowed': bool(local_first.get('allowed_in_current_mode')),
            'local_first_ready': bool(local_first.get('ready')),
        },
    }


def _build_diagnostics(
    *,
    env_status: Mapping[str, object],
    mcp_profile: Mapping[str, object],
    provider_modes: Mapping[str, Mapping[str, object]],
    live_probes: Mapping[str, object],
) -> Dict[str, object]:
    """Build detailed diagnostics bundle (stable sectioned schema)."""
    return {
        'env_status': dict(env_status),
        'mcp_profile': dict(mcp_profile),
        'provider_modes': dict(provider_modes),
        'live_probes': dict(live_probes),
    }


def _build_next_actions(
    *,
    verdict: Mapping[str, object],
    env_status: Mapping[str, object],
    provider_modes: Mapping[str, Mapping[str, object]],
    profile_selection: Mapping[str, str],
    required_servers: List[str],
    live: Mapping[str, object],
    check_live: bool,
) -> List[Dict[str, str]]:
    """Build prioritized next actions from blockers and diagnostics."""
    actions: List[Dict[str, str]] = []
    selected_work_tracking = str(profile_selection.get('work_tracking') or '')
    if selected_work_tracking != 'youtrack':
        actions.append(
            {
                'priority': 'high',
                'action': 'Set MCP profile work_tracking selection to youtrack.',
                'hint': 'Update profile selection and rerun this PoC report.',
            }
        )
    if 'youtrack' not in required_servers:
        actions.append(
            {
                'priority': 'high',
                'action': 'Add youtrack server into MCP gate required servers for this stage.',
                'hint': 'Update MCP assembly/server requirements and rerun gate validation.',
            }
        )
    required_env = env_status.get('required_env')
    if isinstance(required_env, dict):
        missing = []
        for key in YOUTRACK_REQUIRED_ENV:
            payload = required_env.get(key)
            if isinstance(payload, dict) and not bool(payload.get('valid')):
                missing.append(key)
        if missing:
            actions.append(
                {
                    'priority': 'high',
                    'action': 'Set required YouTrack env variables.',
                    'hint': 'Missing/invalid: {0}'.format(','.join(missing)),
                }
            )
    local_first = provider_modes.get('local_first', {})
    if not bool(local_first.get('allowed_in_current_mode')):
        actions.append(
            {
                'priority': 'high',
                'action': 'Fix local-first provider mode lock policy.',
                'hint': 'Ensure adapter mode / single-master flags match intended PoC mode.',
            }
        )
    if check_live:
        mcp_probe = live.get('mcp_probe', {})
        rest_probe = live.get('rest_probe', {})
        if isinstance(mcp_probe, dict) and not bool(mcp_probe.get('ok')):
            actions.append(
                {
                    'priority': 'medium',
                    'action': 'Fix YOUTRACK_MCP_URL endpoint reachability.',
                    'hint': 'Start YouTrack/MCP bridge and verify URL/auth header.',
                }
            )
        if isinstance(rest_probe, dict) and not bool(rest_probe.get('ok')):
            actions.append(
                {
                    'priority': 'medium',
                    'action': 'Fix DI_EFFECT_YOUTRACK_URL REST endpoint reachability.',
                    'hint': 'Start YouTrack server and verify URL/token/project.',
                }
            )
    if bool(verdict.get('ok')) and not actions:
        actions.append(
            {
                'priority': 'info',
                'action': 'PoC passed; keep evidence artifact and promote to dual-track dry-run.',
                'hint': 'Archive this JSON under evidence and run control-plane lock checks.',
            }
        )
    return actions


def _is_placeholder(value: str) -> bool:
    """Return True when value appears to be a placeholder token."""
    token = str(value or '').strip().lower()
    if not token:
        return True
    return any(marker in token for marker in PLACEHOLDER_MARKERS)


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


def _safe_host(url: str) -> str:
    """Return scheme://host[:port]/path for diagnostics."""
    parsed = urlparse(url)
    host = parsed.netloc or parsed.path
    if not parsed.scheme:
        return host
    path = parsed.path or '/'
    return '{0}://{1}{2}'.format(parsed.scheme, host, path)


def _redact_value(key: str, value: str) -> str:
    """Return a redacted preview string for environment diagnostics."""
    token = str(value or '').strip()
    if not token:
        return ''
    upper_key = key.upper()
    if 'TOKEN' in upper_key or 'AUTH' in upper_key:
        return '<set:{0} chars>'.format(len(token))
    if 'URL' in upper_key:
        return _safe_host(token)
    return token[:48]


def _utc_now() -> str:
    """Return current UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
