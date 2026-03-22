"""Tests for di_effect_tooling.repo.docs_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.docs_artifact_defaults import DOCS_ARTIFACTS_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON,
)
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_DIAGRAM_DESIGN_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_GUIDELINES_FULL_MARKDOWN
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_HTML_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_LINKCHECK_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_LAYOUT_COMPARE_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_METRICS_JSON
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON,
)

# ============================================================================
# Tests
# ============================================================================


def test_docs_artifact_root_is_canonical():
    assert DOCS_ARTIFACTS_ROOT == 'var/artifacts/docs'


def test_docs_root_paths_use_root_prefix():
    assert DOCS_HTML_DIR.startswith(DOCS_ARTIFACTS_ROOT + '/')
    assert DOCS_LINKCHECK_DIR.startswith(DOCS_ARTIFACTS_ROOT + '/')
    assert DOCS_METRICS_JSON.startswith(DOCS_ARTIFACTS_ROOT + '/')
    assert DOCS_GUIDELINES_FULL_MARKDOWN.startswith(DOCS_ARTIFACTS_ROOT + '/')


def test_mermaid_paths_are_grouped_under_mermaid_root():
    assert DOCS_MERMAID_DIR.startswith(DOCS_ARTIFACTS_ROOT + '/')
    assert DOCS_MERMAID_LAYOUT_COMPARE_DIR.startswith(DOCS_MERMAID_DIR + '/')


def test_diagram_design_paths_are_grouped_under_diagram_design_root():
    assert DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON.startswith(
        DOCS_DIAGRAM_DESIGN_DIR + '/'
    )
    assert DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON.startswith(
        DOCS_ARTIFACTS_ROOT + '/'
    )
