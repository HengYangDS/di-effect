"""Tests for opportunity artifact defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import REFACTOR_ARTIFACTS_ROOT
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_DESTRUCTIVE_LANE_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_GRAPH_INDEX_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_OPPORTUNITIES_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_OPPORTUNITIES_MARKDOWN,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_OPPORTUNITY_TASKS_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_OPPORTUNITY_WEIGHTS_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.refactor_opportunities import (
    REFACTOR_RECOMMENDATIONS_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_ARTIFACTS_ROOT
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_HISTORY_DIR
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_OPPORTUNITIES_MARKDOWN,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_OPPORTUNITY_TASKS_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_OPPORTUNITY_TUNE_REPORT_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_OPPORTUNITY_WEIGHTS_JSON,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_PROOF_REPORT_JSON
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import (
    SKILLS_PROOF_REPORT_MARKDOWN,
)
from di_effect_tooling.repo.runtime.artifacts.skill_opportunities import SKILLS_PROOF_TASKS_JSON

# ============================================================================
# Tests
# ============================================================================


def test_skills_artifact_root_is_canonical() -> None:
    assert SKILLS_ARTIFACTS_ROOT == 'var/artifacts/skills'


def test_skill_opportunity_paths_use_root_prefixes() -> None:
    assert SKILLS_OPPORTUNITIES_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITIES_MARKDOWN.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_PROOF_REPORT_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_PROOF_REPORT_MARKDOWN.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_PROOF_TASKS_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITY_TUNE_REPORT_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITY_TASKS_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITY_SYNC_POLICY_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_OPPORTUNITY_WEIGHTS_JSON.startswith(SKILLS_ARTIFACTS_ROOT + '/')
    assert SKILLS_HISTORY_DIR.startswith(SKILLS_ARTIFACTS_ROOT + '/')


def test_refactor_opportunity_paths_use_root_prefixes() -> None:
    assert REFACTOR_ARTIFACTS_ROOT == 'var/artifacts/refactor'
    assert REFACTOR_OPPORTUNITIES_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_OPPORTUNITIES_MARKDOWN.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_RECOMMENDATIONS_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_DESTRUCTIVE_LANE_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_GRAPH_INDEX_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_OPPORTUNITY_TASKS_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
    assert REFACTOR_OPPORTUNITY_WEIGHTS_JSON.startswith(REFACTOR_ARTIFACTS_ROOT + '/')
