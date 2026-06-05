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

PUBLIC_DOCSTRING_LABELS = (
    'Responsibility:',
    'Usage:',
    'Boundary:',
)


class _FunctionReturnCounter(ast.NodeVisitor):
    """Count returns in one function without entering nested functions."""

    def __init__(self) -> None:
        self.count = 0

    def visit_Return(self, node: ast.Return) -> None:  # noqa: N802 - ast visitor hook
        """Count one return statement."""
        self.count += 1

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802 - ast visitor hook
        """Skip nested function definitions."""

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802 - ast hook
        """Skip nested async function definitions."""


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


def test_cataloged_public_examples_declare_usage_boundary() -> None:
    root = repository_root()

    offenders = {}
    for example_path in PUBLIC_EXAMPLE_PATHS:
        path = root / example_path
        module = ast.parse(path.read_text(encoding='utf-8'))
        docstring = ast.get_docstring(module) or ''
        missing = tuple(label for label in PUBLIC_DOCSTRING_LABELS if label not in docstring)
        if missing:
            offenders[example_path] = missing

    assert offenders == {}


def test_cataloged_public_runners_return_payload_or_exit_code() -> None:
    root = repository_root()

    offenders = {}
    for example_path in PUBLIC_EXAMPLE_PATHS:
        path = root / example_path
        module = ast.parse(path.read_text(encoding='utf-8'))
        main_functions = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == 'main'
        ]
        if not main_functions:
            continue

        main_function = main_functions[0]
        annotation = ast.unparse(main_function.returns) if main_function.returns else ''
        return_counter = _FunctionReturnCounter()
        for body_node in main_function.body:
            return_counter.visit(body_node)
        if annotation in ('', 'None') or return_counter.count == 0:
            offenders[example_path] = {
                'annotation': annotation or '<missing>',
                'returns': return_counter.count,
            }

    assert offenders == {}
