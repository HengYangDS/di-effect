#!/usr/bin/env python
"""Validate single-master work-tracking control-plane lock semantics.

Exit codes:
  0: policy/runtime lock contract is valid
  1: lock contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import (
    WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON,
)
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
DEFAULT_OUTPUT = WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON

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
        help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run control-plane lock checks."""
    args = prepare_cli_args(
        ctx,
        strict_readiness=strict_readiness,
        env_file=env_file,
        no_env_file=no_env_file,
        output_json=output_json,
        use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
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


def _render_failure_report(
    *,
    issues: Sequence[str],
    statuses: Dict[str, Dict[str, object]],
    strict_readiness: bool,
) -> str:
    """Render one human-facing control-plane lock failure report."""
    provider_lines = []
    for provider in sorted(statuses):
        payload = statuses[provider]
        provider_lines.append(
            '{0}: authoritative={1} locked={2} adapter_only={3} ready={4} violations={5}'.format(
                provider,
                bool(payload.get('authoritative_provider')),
                bool(payload.get('control_plane_locked')),
                bool(payload.get('adapter_only')),
                bool(payload.get('ready')),
                len(payload.get('violations') or []),
            )
        )
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Strict readiness', bool(strict_readiness)),
                ('Master provider', single_master_provider()),
                ('Providers', len(statuses)),
                ('Issues', len(issues)),
            ],
        ),
        render_section('Issues', bullets=list(issues)),
    ]
    if provider_lines:
        sections.append(render_section('Provider Statuses', bullets=provider_lines))
    return render_report('Work-Tracking Control-Plane Lock', sections)


def _render_repo_relative_path(root: Path, path: Path) -> str:
    """Render one repo-relative POSIX path when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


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
        environ, _ = load_work_tracking_env(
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
        write_json_document(
            output_path,
            report,
            indent=2,
            ensure_ascii=True,
            encoding='utf-8',
        )
        emit_check_notice(
            'Work-tracking control-plane lock',
            notice='report written: {0}'.format(_render_repo_relative_path(root, output_path)),
        )

    if issues:
        emit_report(
            _render_failure_report(
                issues=issues,
                statuses=statuses,
                strict_readiness=bool(strict_readiness),
            ),
            level='error',
        )
        return 1
    emit_check_success(
        'Work-tracking control-plane lock',
        detail='strict_readiness={0}'.format('yes' if strict_readiness else 'no'),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
