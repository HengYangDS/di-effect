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
        Path('basics') / 'hello_di.py',
        Path('basics') / 'async_di.py',
        Path('basics') / 'scopes.py',
        Path('basics') / 'effect.py',
        Path('basics') / 'computation.py',
        Path('basics') / 'result.py',
        Path('basics') / 'result_composition.py',
        Path('patterns') / 'factory.py',
        Path('patterns') / 'pipeline.py',
        Path('integrations') / 'database.py',
        Path('integrations') / 'web_flask.py',
        Path('real_world') / 'data_pipeline.py',
        Path('real_world') / 'order_processing.py',
    ]

    for relpath in example_files:
        assert (examples_dir / relpath).exists()
