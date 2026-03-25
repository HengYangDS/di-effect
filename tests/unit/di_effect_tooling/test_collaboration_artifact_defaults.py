"""Tests for di_effect_tooling.repo.collaboration_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_VISUALIZER_DASHBOARD_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_VISUALIZER_INDEX_HTML
from di_effect_tooling.repo.collaboration_artifact_defaults import COMPLIANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    COMPLIANCE_COLLABORATION_HARDENING_JSON,
)
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN,
)
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import MAINTENANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    MAINTENANCE_STYLE_OPPORTUNITIES_JSON,
)
from di_effect_tooling.repo.collaboration_artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT

# ============================================================================
# Tests
# ============================================================================


def test_collaboration_roots_are_canonical():
    assert HANDOFFS_ARTIFACTS_ROOT == 'var/artifacts/handoffs'
    assert SESSION_HANDOFF_REPORTS_ROOT == 'var/reports/agent_session_handoffs'
    assert AGENTIC_ARTIFACTS_ROOT == 'var/artifacts/agentic'
    assert COMPLIANCE_ARTIFACTS_ROOT == 'var/artifacts/compliance'
    assert MAINTENANCE_ARTIFACTS_ROOT == 'var/artifacts/maintenance'


def test_handoff_contract_path_uses_handoff_root():
    assert HANDOFF_RECOVERY_CONTRACT_JSON.startswith(HANDOFFS_ARTIFACTS_ROOT + '/')


def test_agentic_visualizer_paths_use_agentic_root():
    assert AGENTIC_VISUALIZER_DASHBOARD_JSON.startswith(AGENTIC_ARTIFACTS_ROOT + '/')
    assert AGENTIC_VISUALIZER_INDEX_HTML.startswith(AGENTIC_ARTIFACTS_ROOT + '/')


def test_compliance_and_maintenance_paths_use_expected_roots():
    assert COMPLIANCE_COLLABORATION_HARDENING_JSON.startswith(COMPLIANCE_ARTIFACTS_ROOT + '/')
    assert COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN.startswith(COMPLIANCE_ARTIFACTS_ROOT + '/')
    assert MAINTENANCE_STYLE_OPPORTUNITIES_JSON.startswith(MAINTENANCE_ARTIFACTS_ROOT + '/')
