"""Examples index and public-shape smoke tests."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path

import pytest

from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_EXAMPLE_PATHS
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

OBSOLETE_EXAMPLE_POSTURE_TERMS = (
    'Architecture Layer',
    'Contracts Layer',
    'Tools Layer',
    'Solutions Layer',
    'Learning Points',
    'fluent API',
    'platform scenario',
    'quantitative platform',
    'Quantitative Platform',
    'production_db',
)

OBSOLETE_EXAMPLE_POSTURE_PATTERNS = (
    re.compile(r'\b(?:poc|proof-of-concept)\b', flags=re.IGNORECASE),
)

NORMALIZED_PUBLIC_DOCSTRING_PATHS = (
    'examples/core/dependency_injection/injector_basics.py',
    'examples/core/dependency_injection/injector_dependencies.py',
    'examples/core/dependency_injection/injector_scopes.py',
    'examples/core/dependency_injection/injector_async.py',
    'examples/core/results/result_basics.py',
    'examples/core/results/result_patterns.py',
    'examples/core/effects/effect_basics.py',
    'examples/core/effects/computation_basics.py',
)

PUBLIC_DOCSTRING_LABELS = (
    'Responsibility:',
    'Usage:',
    'Boundary:',
)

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


def test_examples_python_sources_do_not_use_obsolete_posture_terms() -> None:
    root = repository_root()
    examples_dir = root / 'examples'

    offenders = {}
    for path in sorted(examples_dir.rglob('*.py')):
        text = path.read_text(encoding='utf-8')
        term_hits = tuple(term for term in OBSOLETE_EXAMPLE_POSTURE_TERMS if term in text)
        pattern_hits = tuple(
            pattern.pattern for pattern in OBSOLETE_EXAMPLE_POSTURE_PATTERNS if pattern.search(text)
        )
        hits = (*term_hits, *pattern_hits)
        if hits:
            offenders[path.relative_to(root).as_posix()] = hits

    assert offenders == {}


def test_normalized_public_examples_declare_usage_boundary() -> None:
    root = repository_root()

    offenders = {}
    for example_path in NORMALIZED_PUBLIC_DOCSTRING_PATHS:
        assert example_path in PUBLIC_EXAMPLE_PATHS
        path = root / example_path
        module = ast.parse(path.read_text(encoding='utf-8'))
        docstring = ast.get_docstring(module) or ''
        missing = tuple(label for label in PUBLIC_DOCSTRING_LABELS if label not in docstring)
        if missing:
            offenders[example_path] = missing

    assert offenders == {}
