"""Tests for CLI config policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.cli_config_policy as cli_config_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'CONFIG_OPTION' in cli_config_policy.CLI_CONFIG_REQUIRED_TOKENS
    assert 'prepare_cli_args' in cli_config_policy.CLI_CONFIG_ENTRYPOINT_TOKENS
    assert cli_config_policy.CLI_CONFIG_SCRIPT_PATH_TOKEN == 'script_path=Path(__file__)'
    assert cli_config_policy.CLI_CONFIG_DOC_PATH.endswith('cli-config-precedence.md')
    assert cli_config_policy.CLI_CONFIG_CACHE_ENABLE_ENV == 'DI_EFFECT_CLI_CONFIG_CACHE'


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'cli_config.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[rules]',
                'required_tokens = ["A", "B"]',
                'entrypoint_tokens = ["prepare_cli_args"]',
                'script_path_token = "script_path=custom"',
                'doc_path = "./docs/custom.md"',
                '',
                '[cache]',
                'enable_env = "ENV_ENABLE"',
                'path_env = "ENV_PATH"',
                'default_path = "./cache/cli_config_custom.json"',
                'version = 5',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_CLI_CONFIG_POLICY_PATH', str(policy_path))
    module = importlib.reload(cli_config_policy)
    try:
        assert module.CLI_CONFIG_REQUIRED_TOKENS == ('A', 'B')
        assert module.CLI_CONFIG_ENTRYPOINT_TOKENS == ('prepare_cli_args',)
        assert module.CLI_CONFIG_SCRIPT_PATH_TOKEN == 'script_path=custom'
        assert module.CLI_CONFIG_DOC_PATH == 'docs/custom.md'
        assert module.CLI_CONFIG_CACHE_ENABLE_ENV == 'ENV_ENABLE'
        assert module.CLI_CONFIG_CACHE_PATH_ENV == 'ENV_PATH'
        assert module.CLI_CONFIG_DEFAULT_CACHE_PATH == 'cache/cli_config_custom.json'
        assert module.CLI_CONFIG_CACHE_VERSION == 5
    finally:
        monkeypatch.delenv('DI_EFFECT_CLI_CONFIG_POLICY_PATH', raising=False)
        importlib.reload(module)
