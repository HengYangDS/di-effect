"""Tests for di_effect_tooling.repo.opportunity_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.opportunity_defaults import REFACTOR_ARTIFACTS_ROOT
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_ARTIFACTS_ROOT
from di_effect_tooling.repo.opportunity_defaults import SKILLS_HISTORY_DIR
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_defaults import refactor_opportunity_tasks_runtime_json

# ============================================================================
# Tests
# ============================================================================


def test_refactor_artifact_root_is_canonical():
    assert REFACTOR_ARTIFACTS_ROOT == 'var/artifacts/refactor'


def test_skills_artifact_root_is_canonical():
    assert SKILLS_ARTIFACTS_ROOT == 'var/artifacts/skills'


def test_opportunity_paths_use_root_prefixes():
    assert REFACTOR_OPPORTUNITIES_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_OPPORTUNITY_TASKS_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITY_TASKS_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_HISTORY_DIR.startswith(SKILLS_ARTIFACTS_ROOT + '/')


def test_refactor_runtime_tasks_path_uses_provider_token():
    assert (
        refactor_opportunity_tasks_runtime_json('gitlab')
        == 'var/artifacts/refactor/opportunity_tasks.gitlab_runtime.json'
    )


def test_refactor_runtime_tasks_path_normalizes_blank_provider():
    assert (
        refactor_opportunity_tasks_runtime_json(' ')
        == 'var/artifacts/refactor/opportunity_tasks.unknown_runtime.json'
    )
