"""Tests for di_effect_tooling.work_tracking.env_contract."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.work_tracking.env_contract as env_contract

# ============================================================================
# Tests
# ============================================================================


def test_generic_placeholder_detection_keeps_example_hosts_usable():
    assert env_contract.is_generic_placeholder_value('__SET_ME__') is True
    assert env_contract.is_generic_placeholder_value(' change_me ') is True
    assert env_contract.is_generic_placeholder_value('https://gitlab.example.com') is False


def test_youtrack_placeholder_detection_marks_example_hosts():
    assert env_contract.is_placeholder_value('https://youtrack.example.com') is True
    assert env_contract.is_placeholder_value('https://youtrack.internal') is False


def test_extract_bearer_token_requires_bearer_prefix():
    assert env_contract.extract_bearer_token('Bearer abc123') == 'abc123'
    assert env_contract.extract_bearer_token('Basic xyz') == ''
    assert env_contract.extract_bearer_token('raw-token') == ''


def test_resolve_youtrack_env_config_derives_base_url_from_mcp_url():
    config = env_contract.resolve_youtrack_env_config(
        {
            env_contract.YOUTRACK_MCP_URL_ENV: 'https://youtrack.internal:8089/api/mcp',
        },
        merge_source_env=False,
    )

    assert config.base_url == 'https://youtrack.internal:8089'


def test_resolve_youtrack_env_config_derives_mcp_url_from_base_url():
    config = env_contract.resolve_youtrack_env_config(
        {
            env_contract.YOUTRACK_URL_ENV: 'https://youtrack.internal:8089',
        },
        merge_source_env=False,
    )

    assert config.mcp_url == 'https://youtrack.internal:8089/mcp'


def test_legacy_youtrack_public_helpers_are_removed():
    assert not hasattr(env_contract, 'canonicalize_youtrack_env')
    assert not hasattr(env_contract, 'derive_youtrack_base_url_from_mcp_url')
    assert not hasattr(env_contract, 'derive_youtrack_mcp_url_from_base_url')


def test_resolve_youtrack_env_config_returns_canonical_runtime_payload():
    config = env_contract.resolve_youtrack_env_config(
        {
            env_contract.YOUTRACK_URL_ENV: 'http://localhost:8081',
            env_contract.YOUTRACK_PORT_ENV: '8080',
            env_contract.YOUTRACK_MCP_URL_ENV: 'http://localhost:8081/mcp',
            env_contract.YOUTRACK_TOKEN_ENV: 'local-token',
            env_contract.YOUTRACK_MCP_AUTH_ENV: '__SET_ME__',
            env_contract.YOUTRACK_PROJECT_ENV: 'PRJ',
        }
    )

    assert config.base_url == 'http://localhost:8080'
    assert config.mcp_url == 'http://localhost:8080/mcp'
    assert config.auth_header == 'Bearer local-token'
    assert config.runtime_endpoint == 'http://localhost:8080/mcp'
    assert config.runtime_host == 'localhost'
    assert config.runtime_port == 8080
    assert config.required_ready is True
    assert config.mcp_ready is True


def test_resolve_youtrack_env_config_treats_example_host_as_missing():
    config = env_contract.resolve_youtrack_env_config(
        {
            env_contract.YOUTRACK_URL_ENV: 'https://youtrack.example.com',
            env_contract.YOUTRACK_TOKEN_ENV: 'token',
            env_contract.YOUTRACK_PROJECT_ENV: 'PRJ',
        }
    )

    assert config.required_ready is False
    assert config.missing_required_env == (env_contract.YOUTRACK_URL_ENV,)


def test_work_tracking_env_groups_are_explicit():
    assert env_contract.GITLAB_REQUIRED_ENV == (
        env_contract.GITLAB_URL_ENV,
        env_contract.GITLAB_TOKEN_ENV,
        env_contract.GITLAB_PROJECT_ID_ENV,
    )
    assert env_contract.YOUTRACK_REQUIRED_ENV == (
        env_contract.YOUTRACK_URL_ENV,
        env_contract.YOUTRACK_TOKEN_ENV,
        env_contract.YOUTRACK_PROJECT_ENV,
    )
    assert env_contract.YOUTRACK_MCP_ENV == (
        env_contract.YOUTRACK_MCP_URL_ENV,
        env_contract.YOUTRACK_MCP_AUTH_ENV,
    )
