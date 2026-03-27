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


def test_derive_youtrack_base_url_from_mcp_url_returns_origin_only():
    assert (
        env_contract.derive_youtrack_base_url_from_mcp_url(
            'https://youtrack.example.com:8089/api/mcp'
        )
        == 'https://youtrack.example.com:8089'
    )
    assert env_contract.derive_youtrack_base_url_from_mcp_url('not-a-url') == ''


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
