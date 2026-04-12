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

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_MCP_PROFILE_BY_PROVIDER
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
    'agentic-memory': ('none',),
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
MCP_PROVIDER_SELECTION_BY_WORK_TRACKING_PROVIDER = {
    'control_plane': 'none',
    'gitlab': 'gitlab',
    'youtrack': 'youtrack',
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
    expected_adapters = _expected_adapter_providers(master=master, allowed=allowed)

    _validate_policy_contract(
        allowed=allowed,
        adapter_only=adapter_only,
        master=master,
        expected_adapters=expected_adapters,
        default_provider=default_provider,
        issues=issues,
    )

    _validate_provider_lock_behaviors(
        allowed=allowed,
        adapter_only=adapter_only,
        master=master,
        issues=issues,
    )
    _validate_env_example_keys(root=root, allowed=allowed, issues=issues)
    _validate_mcp_profile_contract(
        root=root,
        allowed=allowed,
        default_provider=default_provider,
        issues=issues,
    )
    return issues


def _validate_policy_contract(
    *,
    allowed: Tuple[str, ...],
    adapter_only: Tuple[str, ...],
    master: str,
    expected_adapters: Tuple[str, ...],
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

    for provider in expected_adapters:
        if provider not in adapter_only:
            issues.append('adapter-only providers must include {0}'.format(provider))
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
    adapter_only: Tuple[str, ...],
    master: str,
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

    for provider in allowed:
        if provider == master:
            continue
        if provider in adapter_only:
            adapter_payload = resolve_control_plane_lock_status(
                provider,
                allow_adapter_mode=True,
                enforce_single_master=True,
                environ={},
            )
            context = 'adapter provider {0} allow-mode'.format(provider)
            _expect_bool(adapter_payload, 'adapter_only', True, issues, context=context)
            _expect_bool(
                adapter_payload,
                'authoritative_provider',
                False,
                issues,
                context=context,
            )
            _expect_bool(
                adapter_payload,
                'control_plane_locked',
                False,
                issues,
                context=context,
            )
            _expect_bool(
                adapter_payload,
                'allowed_in_current_mode',
                True,
                issues,
                context=context,
            )
            _expect_empty_violations(adapter_payload, issues, context=context)

            adapter_strict_payload = resolve_control_plane_lock_status(
                provider,
                allow_adapter_mode=False,
                enforce_single_master=True,
                environ={},
            )
            violations = _violations(adapter_strict_payload)
            if not any('adapter-only' in item for item in violations):
                issues.append(
                    'adapter strict-mode must report adapter-only violation: {0} -> {1}'.format(
                        provider,
                        '; '.join(violations) or '<none>',
                    )
                )
            continue

        orchestration_payload = resolve_control_plane_lock_status(
            provider,
            allow_adapter_mode=True,
            enforce_single_master=True,
            environ={},
        )
        _expect_bool(
            orchestration_payload,
            'adapter_only',
            False,
            issues,
            context='non-master provider {0}'.format(provider),
        )
        _expect_bool(
            orchestration_payload,
            'authoritative_provider',
            False,
            issues,
            context='non-master provider {0}'.format(provider),
        )
        _expect_bool(
            orchestration_payload,
            'control_plane_locked',
            False,
            issues,
            context='non-master provider {0}'.format(provider),
        )
        context = 'non-master provider {0}'.format(provider)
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
    default_provider: str,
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

    _validate_default_mcp_profile_mapping(
        default_provider=default_provider,
        selected_by_profile=selected_by_profile,
        issues=issues,
    )
    _validate_provider_profile_mapping(
        allowed=allowed,
        selected_by_profile=selected_by_profile,
        issues=issues,
    )


def _validate_default_mcp_profile_mapping(
    *,
    default_provider: str,
    selected_by_profile: Dict[str, str],
    issues: List[str],
) -> None:
    """Validate default provider to default MCP profile alignment."""
    mapped_default_profile = WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.get(default_provider)
    default_profile = str(WORK_TRACKING_DEFAULT_MCP_PROFILE)
    if mapped_default_profile != default_profile:
        issues.append(
            'default work-tracking MCP profile must match default provider mapping: '
            'provider={0} mapped={1} default_profile={2}'.format(
                default_provider,
                mapped_default_profile or '<missing>',
                default_profile,
            )
        )
    _expect_profile_selection_for_provider(
        provider=default_provider,
        profile=default_profile,
        selected_by_profile=selected_by_profile,
        issues=issues,
        context='default work-tracking MCP profile',
    )


def _validate_provider_profile_mapping(
    *,
    allowed: Tuple[str, ...],
    selected_by_profile: Dict[str, str],
    issues: List[str],
) -> None:
    """Validate tracked provider-to-profile mappings against MCP contract profiles."""
    for provider, profile in WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.items():
        if provider not in allowed:
            issues.append(
                'work-tracking MCP profile mapping references unknown policy provider: '
                'provider={0} profile={1}'.format(provider, profile)
            )
            continue
        _expect_profile_selection_for_provider(
            provider=provider,
            profile=str(profile),
            selected_by_profile=selected_by_profile,
            issues=issues,
            context='mapped work-tracking MCP profile',
        )


def _expect_profile_selection_for_provider(
    *,
    provider: str,
    profile: str,
    selected_by_profile: Dict[str, str],
    issues: List[str],
    context: str,
) -> None:
    """Validate one mapped MCP profile against the expected work-tracking selection."""
    expected_selection = MCP_PROVIDER_SELECTION_BY_WORK_TRACKING_PROVIDER.get(provider)
    if expected_selection is None:
        issues.append(
            '{0} lacks MCP provider selection contract: provider={1} profile={2}'.format(
                context,
                provider,
                profile,
            )
        )
        return
    if profile not in selected_by_profile:
        issues.append(
            '{0} missing from contract profiles: provider={1} profile={2}'.format(
                context,
                provider,
                profile,
            )
        )
        return
    selected = selected_by_profile[profile]
    if selected != expected_selection:
        issues.append(
            '{0} selects wrong provider: provider={1} profile={2} expected={3} got={4}'.format(
                context,
                provider,
                profile,
                expected_selection,
                selected,
            )
        )


def _expected_adapter_providers(*, master: str, allowed: Tuple[str, ...]) -> Tuple[str, ...]:
    """Return tracker providers that should be adapter-only under the current master."""
    values = []
    for provider in PRIMARY_TRACKER_PROVIDERS:
        if provider != master and provider in allowed:
            values.append(provider)
    return tuple(values)


def _parse_env_keys(path: Path) -> Set[str]:
    """Parse key names from dotenv-like file."""
    keys: Set[str] = set()
    for raw_line in read_lines(path, encoding='utf-8'):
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
    adapter_only = tuple(str(item) for item in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS)
    master = single_master_provider()
    if issues:
        rows = [
            ('Master provider', master),
            ('Allowed providers', len(allowed)),
        ]
        if adapter_only:
            rows.append(('Adapter providers', ', '.join(adapter_only)))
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
