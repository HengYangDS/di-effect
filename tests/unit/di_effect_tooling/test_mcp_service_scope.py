"""Tests for di_effect_tooling.repo.mcp_service_scope."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.mcp_service_scope as mcp_service_scope

# ============================================================================
# Tests
# ============================================================================


def test_normalize_changed_paths_normalizes_relative_and_windows_paths():
    assert mcp_service_scope.normalize_changed_paths(
        ['./openspec/spec.md', 'tools\\mcp\\demo.json']
    ) == ['openspec/spec.md', 'tools/mcp/demo.json']


def test_resolve_required_services_returns_sorted_unique_services():
    services = mcp_service_scope.resolve_required_services(
        [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py',
            'openspec/changes/ci-arm64-tooling/.openspec.yaml',
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py',
        ]
    )

    assert services == ['openspec', 'youtrack']


def test_resolve_required_services_expands_mcp_core_alias():
    services = mcp_service_scope.resolve_required_services(
        ['packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/spec.py']
    )

    assert services == [
        'di-effect-agents',
        'di-effect-runbook',
        'di-effect-ssot',
        'openspec',
    ]


def test_resolve_required_services_handles_normalized_dot_config_prefix():
    services = mcp_service_scope.resolve_required_services(
        mcp_service_scope.normalize_changed_paths(['.config/tooling/mcp/runtime.toml'])
    )

    assert services == [
        'di-effect-agents',
        'di-effect-runbook',
        'di-effect-ssot',
        'openspec',
    ]
