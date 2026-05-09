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
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.mcp.runtime.assembly.load import load_mcp_assembly
from di_effect_tooling.repo.env.inspection import parse_env_keys
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_MCP_PROFILE_BY_PROVIDER
from di_effect_tooling.repo.work_tracking.policy import required_env_for_provider
from di_effect_tooling.repo.work_tracking.policy import single_master_provider
from di_effect_tooling.work_tracking.runtime.env_contract.gitlab import GITLAB_TIMEOUT_ENV
from di_effect_tooling.work_tracking.runtime.provider import resolve_control_plane_lock_status

# ============================================================================
# Types and Constants
# ============================================================================

ENV_TOOLS_EXAMPLE_REL = TOOLS_ENV_EXAMPLE_REL_PATH
REQUIRED_CORE_PROVIDERS = ('control_plane', 'gitlab')
PRIMARY_TRACKER_PROVIDERS = ('gitlab',)
_DISALLOWED_PROVIDER_TOKEN_PARTS = (
    ('task', 'master'),
    ('task', '-master-ai'),
)
DISALLOWED_PROVIDER_TOKENS = tuple(''.join(parts) for parts in _DISALLOWED_PROVIDER_TOKEN_PARTS)
EXPECTED_ENV_EXAMPLE_SUPPLEMENTS = {
    'gitlab': (GITLAB_TIMEOUT_ENV,),
}
MCP_PROVIDER_SELECTION_BY_WORK_TRACKING_PROVIDER = {
    'control_plane': 'none',
    'gitlab': 'gitlab',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path) -> List[str]:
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
    for provider in REQUIRED_CORE_PROVIDERS:
        if provider not in allowed:
            issues.append(f'required provider missing from policy: {provider}')

    if default_provider != master:
        issues.append(
            f'default provider must equal single master provider: default={default_provider} master={master}'
        )

    for provider in expected_adapters:
        if provider not in adapter_only:
            issues.append(f'adapter-only providers must include {provider}')
    if master in adapter_only:
        issues.append(f'adapter-only providers must not include master provider {master}')

    for provider in allowed:
        token = provider.lower()
        if any(flag in token for flag in DISALLOWED_PROVIDER_TOKENS):
            issues.append(
                f'work-tracking provider list contains orchestration-only token: {provider}'
            )


def _validate_provider_lock_behaviors(
    *,
    allowed: Tuple[str, ...],
    adapter_only: Tuple[str, ...],
    master: str,
    issues: List[str],
) -> None:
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
            context = f'adapter provider {provider} allow-mode'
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
                    'adapter strict-mode must report adapter-only violation: {} -> {}'.format(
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
            context=f'non-master provider {provider}',
        )
        _expect_bool(
            orchestration_payload,
            'authoritative_provider',
            False,
            issues,
            context=f'non-master provider {provider}',
        )
        _expect_bool(
            orchestration_payload,
            'control_plane_locked',
            False,
            issues,
            context=f'non-master provider {provider}',
        )
        context = f'non-master provider {provider}'
        orchestration_violations = _violations(orchestration_payload)
        if not any('single-master authority' in item for item in orchestration_violations):
            issues.append(
                '{} strict-mode must report single-master violation: {}'.format(
                    context,
                    '; '.join(orchestration_violations) or '<none>',
                )
            )


def _validate_env_example_keys(*, root: Path, allowed: Tuple[str, ...], issues: List[str]) -> None:
    env_path = root / ENV_TOOLS_EXAMPLE_REL
    if not env_path.is_file():
        issues.append(f'missing env tools example file: {ENV_TOOLS_EXAMPLE_REL.as_posix()}')
        return
    keys = parse_env_keys(env_path)
    for provider in allowed:
        declared_keys = list(required_env_for_provider(provider))
        declared_keys.extend(EXPECTED_ENV_EXAMPLE_SUPPLEMENTS.get(provider, ()))
        for env_name in declared_keys:
            if env_name not in keys:
                issues.append(
                    f'env tools example missing required key for provider {provider}: {env_name}'
                )


def _validate_mcp_profile_contract(
    *,
    root: Path,
    allowed: Tuple[str, ...],
    default_provider: str,
    issues: List[str],
) -> None:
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
                f'contract profile selects unknown work-tracking provider: profile={profile} provider={provider}'
            )
        if any(flag in provider.lower() for flag in DISALLOWED_PROVIDER_TOKENS):
            issues.append(
                f'contract profile selects orchestration-only provider token: profile={profile} provider={provider}'
            )

    required_profile_selection = _required_contract_profile_selection(
        allowed=allowed,
        default_provider=default_provider,
        issues=issues,
    )
    for profile, allowed_values in required_profile_selection.items():
        if profile not in selected_by_profile:
            issues.append(f'required contract profile missing: {profile}')
            continue
        selected = selected_by_profile[profile]
        if selected not in allowed_values:
            issues.append(
                'contract profile provider mismatch: profile={} expected={} got={}'.format(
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


def _required_contract_profile_selection(
    *,
    allowed: Tuple[str, ...],
    default_provider: str,
    issues: List[str],
) -> Dict[str, Tuple[str, ...]]:
    required: Dict[str, Tuple[str, ...]] = {}
    for provider in allowed:
        profile = WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.get(provider)
        if profile is None:
            issues.append(
                f'work-tracking MCP profile mapping missing for allowed provider: {provider}'
            )
            continue
        selection = MCP_PROVIDER_SELECTION_BY_WORK_TRACKING_PROVIDER.get(provider)
        if selection is None:
            issues.append(
                f'work-tracking provider lacks MCP provider selection contract: {provider}'
            )
            continue
        required[str(profile)] = (selection,)

    if default_provider not in WORK_TRACKING_MCP_PROFILE_BY_PROVIDER:
        issues.append(
            f'default provider missing from work-tracking MCP profile mapping: {default_provider}'
        )
    return required


def _validate_default_mcp_profile_mapping(
    *,
    default_provider: str,
    selected_by_profile: Dict[str, str],
    issues: List[str],
) -> None:
    mapped_default_profile = WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.get(default_provider)
    default_profile = str(WORK_TRACKING_DEFAULT_MCP_PROFILE)
    if mapped_default_profile != default_profile:
        issues.append(
            'default work-tracking MCP profile must match default provider mapping: '
            'provider={} mapped={} default_profile={}'.format(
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
    for provider, profile in WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.items():
        if provider not in allowed:
            issues.append(
                'work-tracking MCP profile mapping references unknown policy provider: '
                f'provider={provider} profile={profile}'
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
    expected_selection = MCP_PROVIDER_SELECTION_BY_WORK_TRACKING_PROVIDER.get(provider)
    if expected_selection is None:
        issues.append(
            f'{context} lacks MCP provider selection contract: provider={provider} profile={profile}'
        )
        return
    if profile not in selected_by_profile:
        issues.append(
            f'{context} missing from contract profiles: provider={provider} profile={profile}'
        )
        return
    selected = selected_by_profile[profile]
    if selected != expected_selection:
        issues.append(
            f'{context} selects wrong provider: provider={provider} profile={profile} expected={expected_selection} got={selected}'
        )


def _expected_adapter_providers(*, master: str, allowed: Tuple[str, ...]) -> Tuple[str, ...]:
    values = []
    for provider in PRIMARY_TRACKER_PROVIDERS:
        if provider != master and provider in allowed:
            values.append(provider)
    return tuple(values)


def _expect_bool(
    payload: Mapping[str, object],
    key: str,
    expected: bool,
    issues: List[str],
    *,
    context: str,
) -> None:
    value = bool(payload.get(key))
    if value != expected:
        issues.append(f'{context} expected {key}={expected} but got {value}')


def _violations(payload: Mapping[str, object]) -> List[str]:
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
    violations = _violations(payload)
    if violations:
        issues.append(
            '{} expected zero violations but got: {}'.format(
                context,
                '; '.join(violations),
            )
        )


def _summary_rows(_root: Path) -> Sequence[Tuple[str, object]]:
    allowed = tuple(str(item) for item in WORK_TRACKING_ALLOWED_PROVIDERS)
    adapter_only = tuple(str(item) for item in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS)
    rows: List[Tuple[str, object]] = [
        ('Master provider', single_master_provider()),
        ('Allowed providers', len(allowed)),
    ]
    if adapter_only:
        rows.append(('Adapter providers', ', '.join(adapter_only)))
    return tuple(rows)


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    'Work-Tracking Provider Contract',
    collect_issues=_collect_issues,
    rows_provider=_summary_rows,
    hint=(
        'Keep provider policy, env example keys, and MCP contract-profile selection aligned '
        'with the single-master work-tracking model.'
    ),
    success_title='Work-tracking provider contract',
    usage=build_command_plane_tool_text('repo.check.runtime.work-tracking.provider-contract'),
    description='Validate work-tracking provider contract completeness.',
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
