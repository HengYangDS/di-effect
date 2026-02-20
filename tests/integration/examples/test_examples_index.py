"""Examples index smoke tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

# ============================================================================
# Helpers
# ============================================================================

pytestmark = pytest.mark.integration

# ============================================================================
# Tests
# ============================================================================


def test_examples_readme_lists_files():
    root = Path(__file__).resolve().parents[3]
    examples_dir = root / 'examples'
    readme_path = examples_dir / 'README.md'

    assert readme_path.exists()
    readme = readme_path.read_text(encoding='utf-8')

    assert readme.strip().startswith('# di-effect Examples')

    example_files = [
        Path('basics') / 'injector_basics.py',
        Path('basics') / 'injector_dependencies.py',
        Path('basics') / 'injector_scopes.py',
        Path('basics') / 'injector_async.py',
        Path('basics') / 'result_basics.py',
        Path('basics') / 'result_patterns.py',
        Path('basics') / 'effect_basics.py',
        Path('basics') / 'effect_patterns.py',
        Path('basics') / 'computation_basics.py',
        Path('basics') / 'markers_advanced.py',
        Path('basics') / 'lazy_dependencies.py',
        Path('patterns') / 'factory.py',
        Path('patterns') / 'pipeline.py',
        Path('integrations') / 'database.py',
        Path('integrations') / 'dataframe_io.py',
        Path('integrations') / 'web_flask.py',
        Path('real_world') / 'data_pipeline.py',
        Path('real_world') / 'order_processing.py',
    ]

    for relpath in example_files:
        assert (examples_dir / relpath).exists()
