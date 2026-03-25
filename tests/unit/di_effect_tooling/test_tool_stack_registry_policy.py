"""Tests for tool stack registry policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import tool_stack_registry_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    by_name = {entry.name: entry for entry in tool_stack_registry_policy.TOOL_STACK_REGISTRY}

    assert tuple(by_name) == (
        'agentic',
        'autonomy',
        'mcp',
        'integration',
        'airflow',
        'dagster',
        'prefect',
        'dolphinscheduler',
        'dbt',
        'datahub',
        'data_map',
        'dolphindb',
        'lineage',
        'bi',
        'monitoring',
        'youtrack',
        'likec4',
    )
    assert by_name['agentic'].tier == 'primary'
    assert by_name['autonomy'].compose == (
        'tools/autonomy/docker-compose.autonomy-dev.yml',
        'tools/autonomy/docker-compose.temporal.yml',
    )
    assert by_name['mcp'].compose == ()
    assert by_name['bi'].tier == 'exploratory'
    assert (
        tool_stack_registry_policy.validate_tool_stack_registry(
            tool_stack_registry_policy.TOOL_STACK_REGISTRY
        )
        == ()
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'tool_stack_registry.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                '',
                '[[stack]]',
                'name = "demo"',
                'area = "supporting_tooling"',
                'tier = "extended"',
                'proof_lane = "manual"',
                'default_enabled = false',
                'readme = "tools/demo/README.md"',
                'compose = ["tools/demo/docker-compose.demo.yml"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', str(policy_path))
    module = importlib.reload(tool_stack_registry_policy)
    try:
        assert len(module.TOOL_STACK_REGISTRY) == 1
        assert module.TOOL_STACK_REGISTRY[0].name == 'demo'
        assert module.TOOL_STACK_REGISTRY[0].readme == 'tools/demo/README.md'
        assert module.TOOL_STACK_REGISTRY[0].compose == ('tools/demo/docker-compose.demo.yml',)
        assert module.validate_tool_stack_registry(module.TOOL_STACK_REGISTRY) == ()
    finally:
        monkeypatch.delenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', raising=False)
        importlib.reload(module)
