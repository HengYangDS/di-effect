"""Examples index smoke tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_EXAMPLE_PATHS
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

# ============================================================================
# Tests
# ============================================================================


def test_examples_index_lists_cataloged_public_entrypoints() -> None:
    root = repository_root()
    examples_dir = root / 'examples'
    index_path = examples_dir / 'index.md'

    assert index_path.exists()
    index = index_path.read_text(encoding='utf-8')

    assert index.strip().startswith('# di-effect Examples Index')

    for example_path in PUBLIC_EXAMPLE_PATHS:
        relpath = Path(example_path).relative_to('examples')
        assert (examples_dir / relpath).exists()
        assert f']({relpath.as_posix()})' in index
