#!/usr/bin/env python
"""Validate single-master work-tracking control-plane lock semantics.

Exit codes:
  0: policy/runtime lock contract is valid
  1: lock contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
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
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON,
)
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT = WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON
YOUTRACK_TOKEN_ENV = 'DI_EFFECT_YOUTRACK_TOKEN'
YOUTRACK_URL_ENV = 'DI_EFFECT_YOUTRACK_URL'
YOUTRACK_MCP_AUTH_ENV = 'YOUTRACK_MCP_AUTH_HEADER'
YOUTRACK_MCP_URL_ENV = 'YOUTRACK_MCP_URL'
PLACEHOLDER_MARKERS = ('__set_me__', 'replace', 'changeme', 'example.com')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate single-master work-tracking control-plane lock semantics.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    strict_readiness: bool = typer.Option(
        False,
        '--strict-readiness',
        help='Require provider readiness (missing env not allowed) in addition to lock semantics.',
    ),
    env_file: str = typer.Option(
        DEFAULT_ENV_FILE,
        '--env-file',
        help='Dotenv file path for readiness checks.',
    ),
    no_env_file: bool = typer.Option(
        False,
        '--no-env-file',
        help='Skip dotenv overlay and use process env only.',
    ),
    output_json: str = typer.Option(
        '',
        '--output-json',
        help='Optional JSON report output path (repo-relative when not absolute).',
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
    """Run control-plane lock checks."""
    args = SimpleNamespace(
        strict_readiness=strict_readiness,
        env_file=env_file,
        no_env_file=no_env_file,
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
    return _run(
        strict_readiness=bool(args.strict_readiness),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        output_json=str(args.output_json),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
    )


# ============================================================================
# Helpers
# ============================================================================


def _collect_status_by_provider(
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, Dict[str, object]]:
    """Collect control-plane lock status for each allowed provider."""
    env_map = dict(environ or {})
    statuses: Dict[str, Dict[str, object]] = {}
    for provider in WORK_TRACKING_ALLOWED_PROVIDERS:
        payload = resolve_control_plane_lock_status(
            provider,
            allow_adapter_mode=False,
            enforce_single_master=True,
            environ=env_map,
        )
        statuses[provider] = payload
    return statuses


def _collect_issues(
    *,
    environ: Optional[Mapping[str, str]] = None,
    strict_readiness: bool = False,
) -> Tuple[List[str], Dict[str, Dict[str, object]]]:
    """Collect lock-contract issues and supporting provider statuses."""
    issues: List[str] = []
    statuses = _collect_status_by_provider(environ=environ)
    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    master = single_master_provider()
    default_provider = str(WORK_TRACKING_DEFAULT_PROVIDER)

    if master not in allowed:
        issues.append(
            'single master provider is not in allowed providers: '
            f'master={master} allowed={",".join(allowed)}'
        )
    if default_provider != master:
        issues.append(
            'default provider must equal single master provider: '
            f'default={default_provider} master={master}'
        )
    if is_adapter_only_provider(master):
        issues.append(f'single master provider must not be adapter-only: {master}')

    for provider in allowed:
        payload = statuses.get(provider, {})
        violations = payload.get('violations')
        if not isinstance(violations, list):
            violations = []
        authoritative = bool(payload.get('authoritative_provider'))
        locked = bool(payload.get('control_plane_locked'))
        adapter_only = bool(payload.get('adapter_only'))
        missing = list(payload.get('missing_env') or [])
        ready = bool(payload.get('ready'))

        if strict_readiness:
            if provider == master:
                if not ready:
                    issues.append(
                        'master provider must be ready in strict-readiness mode: '
                        f'{provider} missing={",".join(str(item) for item in missing) or "<none>"}'
                    )
            elif not ready:
                scope = 'adapter-only' if adapter_only else 'non-master'
                issues.append(
                    '{0} provider is not ready in strict-readiness mode: {1} missing={2}'.format(
                        scope,
                        provider,
                        ','.join(str(item) for item in missing) or '<none>',
                    )
                )

        if provider == master:
            if not authoritative:
                issues.append(f'master provider must be authoritative: {provider}')
            if not locked:
                issues.append(f'master provider must be control-plane locked: {provider}')
            if violations:
                issues.append(
                    'master provider must not emit lock violations: '
                    f'{provider} -> {"; ".join(str(item) for item in violations)}'
                )
            continue

        if authoritative:
            issues.append(f'non-master provider must not be authoritative: {provider}')
        if locked:
            issues.append(f'non-master provider must not be control-plane locked: {provider}')
        if not violations:
            issues.append(f'non-master provider must emit lock violations: {provider}')
            continue
        if adapter_only:
            if not any('adapter-only' in str(item) for item in violations):
                issues.append(
                    'adapter-only provider violations must include adapter-only marker: '
                    f'{provider} -> {"; ".join(str(item) for item in violations)}'
                )
        elif not any('single-master authority' in str(item) for item in violations):
            issues.append(
                'non-master provider violations must include single-master marker: '
                f'{provider} -> {"; ".join(str(item) for item in violations)}'
            )

    return issues, statuses


def _resolve_env_overlay(
    *,
    root: Path,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> Dict[str, str]:
    """Resolve runtime env overlay from process env and optional dotenv file."""
    env = {key: str(value) for key, value in os.environ.items()}
    if not no_env_file:
        env_path = (root / env_file).resolve()
        loaded = load_env_file(env_path)
        for key, value in loaded.items():
            env[str(key)] = str(value)

    if use_mcp_auth_token_fallback:
        token_raw = str(env.get(YOUTRACK_TOKEN_ENV, '') or '')
        if _is_missing_value(token_raw):
            auth_raw = str(env.get(YOUTRACK_MCP_AUTH_ENV, '') or '')
            token = _extract_bearer_token(auth_raw)
            if token:
                env[YOUTRACK_TOKEN_ENV] = token

        url_raw = str(env.get(YOUTRACK_URL_ENV, '') or '')
        if _is_missing_value(url_raw):
            mcp_url = str(env.get(YOUTRACK_MCP_URL_ENV, '') or '')
            derived = _derive_youtrack_base_url_from_mcp_url(mcp_url)
            if derived:
                env[YOUTRACK_URL_ENV] = derived

    return env


def _build_report(
    *,
    issues: List[str],
    statuses: Dict[str, Dict[str, object]],
    strict_readiness: bool,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> Dict[str, object]:
    """Build control-plane lock check report payload."""
    providers: Dict[str, Dict[str, object]] = {}
    for provider in sorted(statuses):
        payload = statuses[provider]
        providers[provider] = {
            'authoritative_provider': bool(payload.get('authoritative_provider')),
            'control_plane_locked': bool(payload.get('control_plane_locked')),
            'adapter_only': bool(payload.get('adapter_only')),
            'ready': bool(payload.get('ready')),
            'allowed_in_current_mode': bool(payload.get('allowed_in_current_mode')),
            'missing_env': list(payload.get('missing_env') or []),
            'violations': list(payload.get('violations') or []),
        }
    return {
        'check': 'work_tracking_control_plane_lock',
        'strict_readiness': bool(strict_readiness),
        'inputs': {
            'env_file': str(env_file),
            'no_env_file': bool(no_env_file),
            'use_mcp_auth_token_fallback': bool(use_mcp_auth_token_fallback),
        },
        'ok': not issues,
        'issue_count': len(issues),
        'issues': list(issues),
        'providers': providers,
    }


def _run(
    *,
    strict_readiness: bool,
    env_file: str,
    no_env_file: bool,
    output_json: str,
    use_mcp_auth_token_fallback: bool = True,
) -> int:
    """Execute control-plane lock checks and optional report emission."""
    root = repo_root()
    environ: Mapping[str, str]
    if strict_readiness:
        environ = _resolve_env_overlay(
            root=root,
            env_file=str(env_file),
            no_env_file=bool(no_env_file),
            use_mcp_auth_token_fallback=bool(use_mcp_auth_token_fallback),
        )
    else:
        # Keep default policy-contract behavior deterministic and env-independent.
        environ = {}

    issues, statuses = _collect_issues(
        environ=environ,
        strict_readiness=bool(strict_readiness),
    )
    report = _build_report(
        issues=issues,
        statuses=statuses,
        strict_readiness=bool(strict_readiness),
        env_file=str(env_file),
        no_env_file=bool(no_env_file),
        use_mcp_auth_token_fallback=bool(use_mcp_auth_token_fallback),
    )
    output_json = str(output_json or '').strip()
    if output_json:
        output_path = Path(output_json)
        if not output_path.is_absolute():
            output_path = root / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
        )
        emit_line('Wrote control-plane lock report: {0}'.format(output_path))

    if issues:
        emit_line('Work-tracking control-plane lock check failed:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line('Provider statuses:')
        for provider in sorted(statuses):
            payload = statuses[provider]
            emit_line(
                '- {0}: authoritative={1} locked={2} adapter_only={3} violations={4}'.format(
                    provider,
                    bool(payload.get('authoritative_provider')),
                    bool(payload.get('control_plane_locked')),
                    bool(payload.get('adapter_only')),
                    len(payload.get('violations') or []),
                )
            )
        return 1
    emit_line(
        'Work-tracking control-plane lock check passed (strict_readiness={0}).'.format(
            bool(strict_readiness)
        )
    )
    return 0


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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
