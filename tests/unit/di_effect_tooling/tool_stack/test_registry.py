"""Tests for tool stack registry policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.tool_stack.catalog as tool_stack_registry_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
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
        'likec4',
    )
    assert by_name['agentic'].tier == 'primary'
    assert by_name['agentic'].launcher == 'compose'
    assert by_name['autonomy'].compose == (
        'tools/autonomy/docker-compose.autonomy-dev.yml',
        'tools/autonomy/docker-compose.temporal.yml',
    )
    assert tuple(profile.target for profile in by_name['autonomy'].launcher_profiles) == (
        'di-effect repo autonomy lifecycle-audit',
        'di-effect repo temporal runtime',
    )
    assert by_name['mcp'].compose == ()
    assert by_name['mcp'].launcher == 'command'
    assert by_name['bi'].tier == 'exploratory'
    assert all(
        entry.readme == f'tools/{entry.name}/README.md'
        for entry in tool_stack_registry_policy.TOOL_STACK_REGISTRY
    )
    assert (
        tool_stack_registry_policy.validate_tool_stack_registry(
            tool_stack_registry_policy.TOOL_STACK_REGISTRY
        )
        == ()
    )


def test_validate_tool_stack_registry_requires_readme_path() -> None:
    issues = tool_stack_registry_policy.validate_tool_stack_registry(
        (
            tool_stack_registry_policy.ToolStackRegistryEntry(
                name='demo',
                area='supporting_tooling',
                tier='extended',
                proof_lane='manual',
                default_enabled=False,
                readme='',
                compose=(),
                launcher='readme-only',
                launcher_profiles=(),
            ),
        )
    )

    assert issues == ('stack `demo` must declare a readme path',)


def test_validate_tool_stack_registry_requires_command_target() -> None:
    issues = tool_stack_registry_policy.validate_tool_stack_registry(
        (
            tool_stack_registry_policy.ToolStackRegistryEntry(
                name='demo',
                area='supporting_tooling',
                tier='extended',
                proof_lane='manual',
                default_enabled=False,
                readme='tools/demo/README.md',
                compose=(),
                launcher='command',
                launcher_profiles=(),
            ),
        )
    )

    assert issues == ('command launcher stack `demo` must declare launcher profiles',)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'tool_stack_registry.toml'
    write_toml_mapping_text_file(
        policy_path,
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
                'launcher = "compose"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', str(policy_path))
    module = importlib.reload(tool_stack_registry_policy)
    try:
        assert len(module.TOOL_STACK_REGISTRY) == 1
        assert module.TOOL_STACK_REGISTRY[0].name == 'demo'
        assert module.TOOL_STACK_REGISTRY[0].readme == 'tools/demo/README.md'
        assert module.TOOL_STACK_REGISTRY[0].compose == ('tools/demo/docker-compose.demo.yml',)
        assert module.TOOL_STACK_REGISTRY[0].launcher == 'compose'
        assert module.validate_tool_stack_registry(module.TOOL_STACK_REGISTRY) == ()
    finally:
        monkeypatch.delenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_can_load_launcher_profiles(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'tool_stack_registry.toml'
    write_toml_mapping_text_file(
        policy_path,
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
                'compose = []',
                'launcher = "command"',
                '',
                '[[stack.launcher_profile]]',
                'variant = ""',
                'target = "di-effect demo cli"',
                'actions = []',
                'default_args = []',
                'example_actions = ["doctor"]',
                'passthrough_actions = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', str(policy_path))
    module = importlib.reload(tool_stack_registry_policy)
    try:
        profile = module.TOOL_STACK_REGISTRY[0].launcher_profiles[0]
        assert module.TOOL_STACK_REGISTRY[0].launcher == 'command'
        assert profile.target == 'di-effect demo cli'
        assert profile.example_actions == ('doctor',)
        assert profile.passthrough_actions is True
    finally:
        monkeypatch.delenv('DI_EFFECT_TOOL_STACK_REGISTRY_POLICY_PATH', raising=False)
        importlib.reload(module)
