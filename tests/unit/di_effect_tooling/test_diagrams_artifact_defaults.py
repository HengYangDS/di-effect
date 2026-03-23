"""Tests for di_effect_tooling.repo.diagrams_artifact_defaults."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_ARTIFACTS_ROOT
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_GRIMP_DIR
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_PYAN_CALL_GRAPH_DOT
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_PYAN_DIR
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_PYREVERSE_DIR

# ============================================================================
# Tests
# ============================================================================


def test_diagrams_artifact_root_is_canonical():
    assert DIAGRAMS_ARTIFACTS_ROOT == 'var/artifacts/diagrams'


def test_diagram_paths_use_diagrams_root():
    assert DIAGRAMS_GRIMP_DIR.startswith(DIAGRAMS_ARTIFACTS_ROOT + '/')
    assert DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON.startswith(DIAGRAMS_GRIMP_DIR + '/')
    assert DIAGRAMS_PYAN_DIR.startswith(DIAGRAMS_ARTIFACTS_ROOT + '/')
    assert DIAGRAMS_PYAN_CALL_GRAPH_DOT.startswith(DIAGRAMS_PYAN_DIR + '/')
    assert DIAGRAMS_PYREVERSE_DIR.startswith(DIAGRAMS_ARTIFACTS_ROOT + '/')
