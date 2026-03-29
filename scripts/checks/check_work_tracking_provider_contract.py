#!/usr/bin/env python
"""Validate work-tracking provider contract completeness.

Exit codes:
  0: provider contract is valid
  1: provider contract violations detected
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
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import required_env_for_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
from di_effect_tooling.work_tracking.env_contract import GITLAB_TIMEOUT_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_PORT_ENV
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_TIMEOUT_ENV
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ENV_TOOLS_EXAMPLE_REL = TOOLS_ENV_EXAMPLE_REL_PATH

REQUIRED_CORE_PROVIDERS = ('gitlab', 'youtrack')
PRIMARY_TRACKER_PROVIDERS = ('gitlab', 'youtrack')

DISALLOWED_PROVIDER_TOKENS = (
    'taskmaster',
    'task-master-ai',
)

REQUIRED_CONTRACT_PROFILE_SELECTION = {
    'agentic-team': ('youtrack',),
    'agentic-team-gitlab': ('gitlab',),
}
EXPECTED_ENV_EXAMPLE_SUPPLEMENTS = {
    'gitlab': (GITLAB_TIMEOUT_ENV,),
    'youtrack': (
        YOUTRACK_TIMEOUT_ENV,
        YOUTRACK_PORT_ENV,
        *YOUTRACK_MCP_ENV,
    ),
}

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path) -> List[str]:
    """Collect provider contract violations."""
    issues: List[str] = []

    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    adapter_only = tuple(str(item) for item in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS)
    master = single_master_provider()
    default_provider = str(WORK_TRACKING_DEFAULT_PROVIDER)
    expected_adapter = _expected_adapter_provider(master=master, allowed=allowed)

    _validate_policy_contract(
        allowed=allowed,
        adapter_only=adapter_only,
        master=master,
        expected_adapter=expected_adapter,
        default_provider=default_provider,
        issues=issues,
    )

    _validate_provider_lock_behaviors(
        allowed=allowed,
        master=master,
        expected_adapter=expected_adapter,
        issues=issues,
    )
    _validate_env_example_keys(root=root, allowed=allowed, issues=issues)
    _validate_mcp_profile_contract(
        root=root, allowed=allowed, expected_adapter=expected_adapter, issues=issues
    )
    return issues


def _validate_policy_contract(
    *,
    allowed: Tuple[str, ...],
    adapter_only: Tuple[str, ...],
    master: str,
    expected_adapter: Optional[str],
    default_provider: str,
    issues: List[str],
) -> None:
    """Validate provider policy-level invariants."""
    for provider in REQUIRED_CORE_PROVIDERS:
        if provider not in allowed:
            issues.append('required provider missing from policy: {0}'.format(provider))

    if default_provider != master:
        issues.append(
            'default provider must equal single master provider: default={0} master={1}'.format(
                default_provider,
                master,
            )
        )

    if expected_adapter and expected_adapter not in adapter_only:
        issues.append('adapter-only providers must include {0}'.format(expected_adapter))
    if master in adapter_only:
        issues.append('adapter-only providers must not include master provider {0}'.format(master))

    for provider in allowed:
        token = provider.lower()
        if any(flag in token for flag in DISALLOWED_PROVIDER_TOKENS):
            issues.append(
                'work-tracking provider list contains orchestration-only token: {0}'.format(
                    provider
                )
            )


def _validate_provider_lock_behaviors(
    *,
    allowed: Tuple[str, ...],
    master: str,
    expected_adapter: Optional[str],
    issues: List[str],
) -> None:
    """Validate runtime lock behavior for master, adapter, and orchestrator providers."""
    master_payload = resolve_control_plane_lock_status(
        master,
        allow_adapter_mode=False,
        enforce_single_master=True,
        environ={},
    )
    _expect_bool(master_payload, 'authoritative_provider', True, issues, context='master')
    _expect_bool(master_payload, 'control_plane_locked', True, issues, context='master')
    _expect_empty_violations(master_payload, issues, context='master')

    if expected_adapter:
        adapter_payload = resolve_control_plane_lock_status(
            expected_adapter,
            allow_adapter_mode=True,
            enforce_single_master=True,
            environ={},
        )
        _expect_bool(adapter_payload, 'adapter_only', True, issues, context='adapter allow-mode')
        _expect_bool(
            adapter_payload,
            'authoritative_provider',
            False,
            issues,
            context='adapter allow-mode',
        )
        _expect_bool(
            adapter_payload, 'control_plane_locked', False, issues, context='adapter allow-mode'
        )
        _expect_bool(
            adapter_payload,
            'allowed_in_current_mode',
            True,
            issues,
            context='adapter allow-mode',
        )
        _expect_empty_violations(adapter_payload, issues, context='adapter allow-mode')

        adapter_strict_payload = resolve_control_plane_lock_status(
            expected_adapter,
            allow_adapter_mode=False,
            enforce_single_master=True,
            environ={},
        )
        violations = _violations(adapter_strict_payload)
        if not any('adapter-only' in item for item in violations):
            issues.append(
                'adapter strict-mode must report adapter-only violation: {0}'.format(
                    '; '.join(violations) or '<none>'
                )
            )

    non_master_providers = tuple(
        provider for provider in allowed if provider != master and provider != expected_adapter
    )
    for provider in non_master_providers:
        orchestration_payload = resolve_control_plane_lock_status(
            provider,
            allow_adapter_mode=False,
            enforce_single_master=True,
            environ={},
        )
        context = 'non-master provider {0}'.format(provider)
        _expect_bool(
            orchestration_payload,
            'authoritative_provider',
            False,
            issues,
            context=context,
        )
        _expect_bool(
            orchestration_payload,
            'control_plane_locked',
            False,
            issues,
            context=context,
        )
        orchestration_violations = _violations(orchestration_payload)
        if not any('single-master authority' in item for item in orchestration_violations):
            issues.append(
                '{0} strict-mode must report single-master violation: {1}'.format(
                    context,
                    '; '.join(orchestration_violations) or '<none>',
                )
            )


def _validate_env_example_keys(*, root: Path, allowed: Tuple[str, ...], issues: List[str]) -> None:
    """Validate that example env declares required keys for all providers."""
    env_path = root / ENV_TOOLS_EXAMPLE_REL
    if not env_path.is_file():
        issues.append(
            'missing env tools example file: {0}'.format(ENV_TOOLS_EXAMPLE_REL.as_posix())
        )
        return
    keys = _parse_env_keys(env_path)
    for provider in allowed:
        declared_keys = list(required_env_for_provider(provider))
        declared_keys.extend(EXPECTED_ENV_EXAMPLE_SUPPLEMENTS.get(provider, ()))
        for env_name in declared_keys:
            if env_name not in keys:
                issues.append(
                    'env tools example missing required key for provider {0}: {1}'.format(
                        provider,
                        env_name,
                    )
                )


def _validate_mcp_profile_contract(
    *,
    root: Path,
    allowed: Tuple[str, ...],
    expected_adapter: Optional[str],
    issues: List[str],
) -> None:
    """Validate MCP contract-profile to work-tracking provider mapping."""
    assembly = load_mcp_assembly(root=root)
    allowed_selection = set(allowed)
    allowed_selection.add('none')
    selected_by_profile: Dict[str, str] = {}

    for profile in assembly.contract_profiles:
        selection = assembly.profile_provider_selection(profile)
        provider = str(selection.get('work_tracking', 'none'))
        selected_by_profile[str(profile)] = provider
        if provider not in allowed_selection:
            issues.append(
                'contract profile selects unknown work-tracking provider: profile={0} provider={1}'.format(
                    profile,
                    provider,
                )
            )
        if any(flag in provider.lower() for flag in DISALLOWED_PROVIDER_TOKENS):
            issues.append(
                'contract profile selects orchestration-only provider token: profile={0} provider={1}'.format(
                    profile,
                    provider,
                )
            )

    for profile, allowed_values in REQUIRED_CONTRACT_PROFILE_SELECTION.items():
        if profile not in selected_by_profile:
            issues.append('required contract profile missing: {0}'.format(profile))
            continue
        selected = selected_by_profile[profile]
        if selected not in allowed_values:
            issues.append(
                'contract profile provider mismatch: profile={0} expected={1} got={2}'.format(
                    profile,
                    ','.join(allowed_values),
                    selected,
                )
            )

    if expected_adapter and expected_adapter not in set(selected_by_profile.values()):
        adapter_allowed_by_contract = any(
            expected_adapter in tuple(values)
            for values in REQUIRED_CONTRACT_PROFILE_SELECTION.values()
        )
        if not adapter_allowed_by_contract:
            issues.append(
                'no contract profile selects or allows adapter provider {0}'.format(
                    expected_adapter
                )
            )


def _expected_adapter_provider(*, master: str, allowed: Tuple[str, ...]) -> Optional[str]:
    """Return expected adapter provider paired with current master."""
    for provider in PRIMARY_TRACKER_PROVIDERS:
        if provider != master and provider in allowed:
            return provider
    return None


def _parse_env_keys(path: Path) -> Set[str]:
    """Parse key names from dotenv-like file."""
    keys: Set[str] = set()
    for raw_line in path.read_text(encoding='utf-8-sig').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key = line.split('=', 1)[0].strip()
        if key:
            keys.add(key)
    return keys


def _expect_bool(
    payload: Mapping[str, object],
    key: str,
    expected: bool,
    issues: List[str],
    *,
    context: str,
) -> None:
    """Expect one boolean field in one payload."""
    value = bool(payload.get(key))
    if value != expected:
        issues.append('{0} expected {1}={2} but got {3}'.format(context, key, expected, value))


def _violations(payload: Mapping[str, object]) -> List[str]:
    """Return normalized violations list from payload."""
    raw = payload.get('violations')
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw]


def _expect_empty_violations(
    payload: Mapping[str, object],
    issues: List[str],
    *,
    context: str,
) -> None:
    """Expect zero violations in one payload."""
    violations = _violations(payload)
    if violations:
        issues.append(
            '{0} expected zero violations but got: {1}'.format(
                context,
                '; '.join(violations),
            )
        )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    master = single_master_provider()
    expected_adapter = _expected_adapter_provider(master=master, allowed=allowed)
    if issues:
        rows = [
            ('Master provider', master),
            ('Allowed providers', len(allowed)),
        ]
        if expected_adapter:
            rows.append(('Adapter provider', expected_adapter))
        emit_check_failure_report(
            'Work-Tracking Provider Contract',
            rows=rows,
            issues=issues,
            hint=(
                'Keep provider policy, env example keys, and MCP contract-profile selection '
                'aligned with the single-master work-tracking model.'
            ),
        )
        return 1
    emit_check_success('Work-tracking provider contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
