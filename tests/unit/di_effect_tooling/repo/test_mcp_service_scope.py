"""Tests for di_effect_tooling.repo.runtime.changed_scope.governance_facts.mcp_services."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.runtime.changed_scope.governance_facts.mcp_services as mcp_service_scope

# ============================================================================
# Tests
# ============================================================================


def test_normalize_changed_paths_normalizes_relative_and_windows_paths() -> None:
    assert mcp_service_scope.normalize_changed_paths(
        ['./openspec/spec.md', 'tools\\mcp\\demo.json']
    ) == ['openspec/spec.md', 'tools/mcp/demo.json']


def test_normalize_changed_paths_preserves_dot_prefixed_repo_roots() -> None:
    assert mcp_service_scope.normalize_changed_paths(
        ['./.config/tooling/mcp/runtime.toml', './.githooks/pre-commit']
    ) == ['.config/tooling/mcp/runtime.toml', '.githooks/pre-commit']


def test_resolve_required_services_returns_sorted_unique_services() -> None:
    services = mcp_service_scope.resolve_required_services(
        [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/probe.py',
            'packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/container_mcp_smoke.py',
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/probe.py',
        ]
    )

    assert services == ['di-effect-control-plane', 'openspec']


def test_resolve_required_services_expands_mcp_core_alias() -> None:
    services = mcp_service_scope.resolve_required_services(
        [
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/'
            'runtime_spec/model.py'
        ]
    )

    assert services == [
        'di-effect-control-plane',
        'di-effect-runbook',
        'di-effect-ssot',
        'openspec',
    ]


def test_resolve_required_services_accepts_dot_prefixed_mcp_config_scope() -> None:
    services = mcp_service_scope.resolve_required_services(
        mcp_service_scope.normalize_changed_paths(['./.config/tooling/mcp/runtime.toml'])
    )

    assert services == [
        'di-effect-control-plane',
        'di-effect-runbook',
        'di-effect-ssot',
        'openspec',
    ]


def test_resolve_required_services_ignores_plain_openspec_docs() -> None:
    services = mcp_service_scope.resolve_required_services(
        [
            'openspec/changes/demo/proposal.md',
            'openspec/specs/proof-lane-execution/spec.md',
            'docs/guides/reference/spec-workflow.md',
        ]
    )

    assert services == []


def test_resolve_required_services_requires_openspec_for_mcp_bridge_surfaces() -> None:
    services = mcp_service_scope.resolve_required_services(
        ['packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/container_mcp_smoke.py']
    )

    assert services == ['openspec']
