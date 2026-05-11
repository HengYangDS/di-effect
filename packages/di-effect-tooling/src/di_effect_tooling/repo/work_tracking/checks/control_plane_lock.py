"""Control-plane lock check runtime for work-tracking policy validation.

Responsibility: validate single-master lock semantics, emit human-facing reports, and optionally write JSON evidence.
Usage: call ``run(args)`` from thin script wrappers or sibling workflows.
Boundary: check orchestration only; provider policy/runtime logic stays in lower-level package modules.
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

from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.diagnostics import write_diagnostic_report
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking.policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking.policy import single_master_provider
from di_effect_tooling.work_tracking.runtime.env import load_work_tracking_env
from di_effect_tooling.work_tracking.runtime.provider import resolve_control_plane_lock_status

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON
DEFAULTS = RuntimeNamespace(
    strict_readiness=False,
    env_file=TOOLS_ENV_LOCAL_REL,
    no_env_file=False,
    output_json='',
    use_mcp_auth_token_fallback=True,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace, *, root: Optional[Path] = None) -> int:
    """Dispatch one normalized CLI payload into the control-plane lock check runtime."""
    return run_control_plane_lock_check(
        strict_readiness=bool(args.strict_readiness),
        env_file=str(args.env_file),
        no_env_file=bool(args.no_env_file),
        output_json=str(args.output_json),
        use_mcp_auth_token_fallback=bool(args.use_mcp_auth_token_fallback),
        root=root,
    )


def run_control_plane_lock_check(
    *,
    strict_readiness: bool,
    env_file: str,
    no_env_file: bool,
    output_json: str,
    use_mcp_auth_token_fallback: bool = True,
    root: Optional[Path] = None,
) -> int:
    """Execute control-plane lock checks and optional report emission."""
    base_root = root or repo_root()
    environ: Mapping[str, str]
    if strict_readiness:
        environ, _ = load_work_tracking_env(
            root=base_root,
            env_file=str(env_file),
            no_env_file=bool(no_env_file),
            use_mcp_auth_token_fallback=bool(use_mcp_auth_token_fallback),
        )
    else:
        environ = {}

    issues, statuses = _collect_issues(
        environ=environ,
        strict_readiness=bool(strict_readiness),
    )
    report_payload = _build_report(
        issues=issues,
        statuses=statuses,
        strict_readiness=bool(strict_readiness),
        env_file=str(env_file),
        no_env_file=bool(no_env_file),
        use_mcp_auth_token_fallback=bool(use_mcp_auth_token_fallback),
    )
    report = write_diagnostic_report(
        root=base_root,
        output_json=str(output_json),
        payload=report_payload,
        issues=issues,
    )
    if report.output_path is not None:
        emit_check_notice(
            'Work-tracking control-plane lock',
            notice=f'report written: {format_path(report.output_path, base_root)}',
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
        return int(report.exit_code)
    emit_check_success(
        'Work-tracking control-plane lock',
        detail='strict_readiness={}'.format('yes' if strict_readiness else 'no'),
    )
    return int(report.exit_code)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_status_by_provider(
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, Dict[str, object]]:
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
    statuses = _collect_status_by_provider(environ=environ)
    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    master = single_master_provider()
    default_provider = str(WORK_TRACKING_DEFAULT_PROVIDER)
    issues = _global_policy_issues(
        allowed=allowed,
        master=master,
        default_provider=default_provider,
    )

    for provider in allowed:
        payload = statuses.get(provider, {})
        violations = _normalized_violations(payload)
        authoritative = bool(payload.get('authoritative_provider'))
        locked = bool(payload.get('control_plane_locked'))
        adapter_only = bool(payload.get('adapter_only'))
        missing = _normalized_list(payload.get('missing_env'))
        ready = bool(payload.get('ready'))

        issues.extend(
            _readiness_issues(
                provider=provider,
                master=master,
                adapter_only=adapter_only,
                ready=ready,
                missing=missing,
                strict_readiness=bool(strict_readiness),
            )
        )
        if provider == master:
            issues.extend(
                _master_provider_issues(
                    provider=provider,
                    authoritative=authoritative,
                    locked=locked,
                    violations=violations,
                )
            )
        else:
            issues.extend(
                _non_master_provider_issues(
                    provider=provider,
                    authoritative=authoritative,
                    locked=locked,
                    adapter_only=adapter_only,
                    violations=violations,
                )
            )

    return issues, statuses


def _global_policy_issues(
    *,
    allowed: Sequence[str],
    master: str,
    default_provider: str,
) -> List[str]:
    issues: List[str] = []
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
    return issues


def _readiness_issues(
    *,
    provider: str,
    master: str,
    adapter_only: bool,
    ready: bool,
    missing: Sequence[object],
    strict_readiness: bool,
) -> List[str]:
    if not strict_readiness or ready:
        return []
    missing_text = ','.join(str(item) for item in missing) or '<none>'
    if provider == master:
        return [
            'master provider must be ready in strict-readiness mode: '
            f'{provider} missing={missing_text}'
        ]
    scope = 'adapter-only' if adapter_only else 'non-master'
    return [
        f'{scope} provider is not ready in strict-readiness mode: {provider} missing={missing_text}'
    ]


def _master_provider_issues(
    *,
    provider: str,
    authoritative: bool,
    locked: bool,
    violations: Sequence[object],
) -> List[str]:
    issues: List[str] = []
    if not authoritative:
        issues.append(f'master provider must be authoritative: {provider}')
    if not locked:
        issues.append(f'master provider must be control-plane locked: {provider}')
    if violations:
        issues.append(
            'master provider must not emit lock violations: '
            f'{provider} -> {"; ".join(str(item) for item in violations)}'
        )
    return issues


def _non_master_provider_issues(
    *,
    provider: str,
    authoritative: bool,
    locked: bool,
    adapter_only: bool,
    violations: Sequence[object],
) -> List[str]:
    issues: List[str] = []
    if authoritative:
        issues.append(f'non-master provider must not be authoritative: {provider}')
    if locked:
        issues.append(f'non-master provider must not be control-plane locked: {provider}')
    if not violations:
        issues.append(f'non-master provider must emit lock violations: {provider}')
        return issues
    if adapter_only:
        if not any('adapter-only' in str(item) for item in violations):
            issues.append(
                'adapter-only provider violations must include adapter-only marker: '
                f'{provider} -> {"; ".join(str(item) for item in violations)}'
            )
        return issues
    if not any('single-master authority' in str(item) for item in violations):
        issues.append(
            'non-master provider violations must include single-master marker: '
            f'{provider} -> {"; ".join(str(item) for item in violations)}'
        )
    return issues


def _normalized_violations(payload: Mapping[str, object]) -> List[object]:
    violations = payload.get('violations')
    if isinstance(violations, list):
        return list(violations)
    return []


def _normalized_list(value: object) -> List[object]:
    return list(value) if isinstance(value, list) else []


def _build_report(
    *,
    issues: List[str],
    statuses: Dict[str, Dict[str, object]],
    strict_readiness: bool,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> Dict[str, object]:
    providers: Dict[str, Dict[str, object]] = {}
    for provider in sorted(statuses):
        payload = statuses[provider]
        providers[provider] = {
            'authoritative_provider': bool(payload.get('authoritative_provider')),
            'control_plane_locked': bool(payload.get('control_plane_locked')),
            'adapter_only': bool(payload.get('adapter_only')),
            'ready': bool(payload.get('ready')),
            'allowed_in_current_mode': bool(payload.get('allowed_in_current_mode')),
            'missing_env': _normalized_list(payload.get('missing_env')),
            'violations': _normalized_list(payload.get('violations')),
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
    provider_lines = []
    for provider in sorted(statuses):
        payload = statuses[provider]
        provider_lines.append(
            '{}: authoritative={} locked={} adapter_only={} ready={} violations={}'.format(
                provider,
                bool(payload.get('authoritative_provider')),
                bool(payload.get('control_plane_locked')),
                bool(payload.get('adapter_only')),
                bool(payload.get('ready')),
                len(_normalized_violations(payload)),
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
