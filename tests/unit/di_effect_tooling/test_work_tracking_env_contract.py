"""Tests for work-tracking env contract modules."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.work_tracking.runtime.env_contract.gitlab as gitlab_env
import di_effect_tooling.work_tracking.runtime.env_contract.placeholders as placeholder_env

# ============================================================================
# Tests
# ============================================================================


def test_generic_placeholder_detection_keeps_example_hosts_usable() -> None:
    assert placeholder_env.is_generic_placeholder_value('__SET_ME__') is True
    assert placeholder_env.is_generic_placeholder_value(' change_me ') is True
    assert placeholder_env.is_generic_placeholder_value('https://gitlab.example.com') is False


def test_provider_placeholder_detection_marks_example_hosts() -> None:
    assert placeholder_env.is_placeholder_value('https://tracker.example.com') is True
    assert placeholder_env.is_placeholder_value('https://gitlab.internal') is False


def test_work_tracking_env_groups_are_explicit() -> None:
    assert gitlab_env.GITLAB_REQUIRED_ENV == (
        gitlab_env.GITLAB_URL_ENV,
        gitlab_env.GITLAB_TOKEN_ENV,
        gitlab_env.GITLAB_PROJECT_ID_ENV,
    )
