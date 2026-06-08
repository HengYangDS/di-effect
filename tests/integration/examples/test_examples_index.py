"""Examples index and public-shape smoke tests."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path

import pytest

from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_E2E_EXAMPLE_PATH
from di_effect_tooling.workflow.execution.example_catalog import (
    DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
)
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import (
    DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS,
)
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_SPEC_SOURCE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import DEFAULT_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import EXAMPLE_CATALOG
from di_effect_tooling.workflow.execution.example_catalog import NOTEBOOK_CATALOG
from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_EXIT_CODE_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_NOTEBOOK_PATHS
from di_effect_tooling.workflow.execution.example_catalog import (
    PUBLIC_NOTEBOOK_REFERENCE_EXAMPLE_PATHS,
)
from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_PAYLOAD_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import PUBLIC_SPEC_SOURCE_PATHS
from di_effect_tooling.workflow.execution.example_docs import render_catalog_proof_matrix_projection
from di_effect_tooling.workflow.execution.example_docs import render_notebook_catalog_projection
from di_effect_tooling.workflow.execution.example_docs import render_public_catalog_projection
from tests._factories import repository_root
from tests._json import load_json_document_file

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
    'Solution:',
    'Next: Read',
    'real-world',
)

OBSOLETE_EXAMPLE_POSTURE_PATTERNS = (
    re.compile(r'\b(?:poc|proof-of-concept)\b', flags=re.IGNORECASE),
)

ALLOWED_EXAMPLES_ROOT_DIRS = frozenset(
    (
        '_runtime',
        'core',
        'data_platform',
        'pipeline_dsl',
    )
)

ALLOWED_EXAMPLES_ROOT_FILES = frozenset(
    (
        'CONTRIBUTING.md',
        'README.md',
        '__init__.py',
        'catalog-governance.md',
        'index.md',
        'reference.md',
    )
)

FORBIDDEN_EXAMPLES_PATH_PARTS = frozenset(
    (
        '_support',
        'fixtures',
        'learning',
        'production',
        'solutions',
        'var',
    )
)

APPROVED_DATA_PLATFORM_FIXTURE_ROOTS = frozenset((('governance', 'external_runtime_profile'),))

PUBLIC_DOCSTRING_LABELS = (
    'Responsibility:',
    'Usage:',
    'Boundary:',
)

PUBLIC_CATALOG_PROJECTION_START = '<!-- DOC-AUTO: examples_public_catalog:start -->'
PUBLIC_CATALOG_PROJECTION_END = '<!-- /DOC-AUTO -->'
NOTEBOOK_CATALOG_PROJECTION_START = '<!-- DOC-AUTO: examples_notebook_catalog:start -->'
NOTEBOOK_CATALOG_PROJECTION_END = '<!-- /DOC-AUTO -->'
README_PROOF_MATRIX_START = '<!-- DOC-AUTO: examples_proof_matrix:start -->'
README_PROOF_MATRIX_END = '<!-- /DOC-AUTO -->'
CATALOG_GOVERNANCE_PROGRESS_HEADINGS = (
    '## Closed In This Pass',
    '## Follow-Up Plan',
    '### Phase ',
)

OBSOLETE_NOTEBOOK_TERMS = (
    'fluent API',
    'Production-Ready',
    'production-ready',
    'production monitoring',
    'Production Readiness',
    'Production Code',
    'ready for production',
    'Click to see solution',
    'Solution:',
)

FORBIDDEN_NOTEBOOK_SOURCE_TERMS = {
    'from di_effect_core.injector import Injector': 'noncanonical injector import',
    'from di_effect_data.pipeline.steps import': 'noncanonical pipeline import',
    'di_effect_data.runtime.context': 'retired pipeline runtime context import',
    '._registry': 'private implementation state',
    '_registry._bindings': 'private implementation state',
    'ModuleNotFoundError': 'local environment troubleshooting',
    'pip install -e': 'local package installation hint',
    'Completed 01-03 notebooks': 'obsolete notebook sequence label',
}

NOTEBOOK_FORBIDDEN_CODE_CELL_LINE_PREFIXES = ('%', '!')

HELLO_DI_NOTEBOOK_PATH = 'examples/core/notebooks/quickstart/hello_di.ipynb'

HELLO_DI_REQUIRED_TERMS = (
    'from di_effect_core.injector.variants.core import Injector',
    'examples/core/dependency_injection/injector_basics.py',
)

HELLO_DI_ERROR_HEADINGS = (
    '### Error 1: Missing Registration',
    '### Error 2: Annotation Points At The Wrong Service',
    '### Error 3: Circular Dependencies',
)

NOTEBOOK_REQUIRED_SOURCE_TERMS_BY_PATH = {
    'examples/core/notebooks/quickstart/result_patterns.ipynb': (
        'examples/core/results/result_patterns.py',
        'from di_effect_core.result.outcomes import Failure',
        '.flat_map(validate_positive)',
    ),
    'examples/pipeline_dsl/notebooks/quickstart/first_pipeline.ipynb': (
        'examples/pipeline_dsl/pipeline_hello_world.py',
        'from di_effect_core.markers.injection import Param',
        'run_pipeline_locally(spec, overrides=',
    ),
    'examples/pipeline_dsl/notebooks/quickstart/runtime_patterns.ipynb': (
        'examples/pipeline_dsl/spec_plan_runner.py',
        'compile_pipeline(spec)',
        'DEFAULT_PIPELINE_RUNNER.run_plan(plan, overrides=',
    ),
}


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
# Private Helpers
# ============================================================================


def _assert_no_duplicates(name: str, values: tuple[str, ...]) -> None:
    """Assert one catalog tuple is unique."""
    duplicates = sorted({value for value in values if values.count(value) > 1})
    assert duplicates == [], name


def _extract_markdown_block(text: str, start: str, end: str) -> str:
    start_index = text.index(start)
    end_index = text.index(end, start_index) + len(end)
    return text[start_index:end_index]


def _tracked_examples_paths(root: Path) -> tuple[Path, ...]:
    paths = git_ls_files(root, ('examples',), suffixes=None)
    assert paths is not None
    return tuple(sorted(path.relative_to(root) for path in paths))


def _notebook_cell_source(cell: dict[str, object]) -> str:
    source = cell.get('source', ())
    if isinstance(source, str):
        return source
    return ''.join(str(part) for part in source)


# ============================================================================
# Tests
# ============================================================================


def test_examples_index_lists_cataloged_public_entrypoints() -> None:
    root = repository_root()
    examples_dir = root / 'examples'
    index_path = examples_dir / 'index.md'
    tracked_examples = {path.as_posix() for path in _tracked_examples_paths(root)}

    assert index_path.exists()
    index = index_path.read_text(encoding='utf-8')

    assert index.strip().startswith('# di-effect Examples Index')

    for example_path in PUBLIC_EXAMPLE_PATHS:
        relpath = Path(example_path).relative_to('examples')
        assert example_path in tracked_examples
        assert (examples_dir / relpath).exists()
        assert f']({relpath.as_posix()})' in index


def test_examples_tracked_topology_rejects_second_owner_roots_and_runtime_state() -> None:
    root = repository_root()

    offenders = {}
    for relative_path in _tracked_examples_paths(root):
        parts = relative_path.parts
        if len(parts) < 2 or parts[0] != 'examples':
            offenders[relative_path.as_posix()] = 'outside examples'
            continue

        root_entry = parts[1]
        if len(parts) == 2:
            if root_entry not in ALLOWED_EXAMPLES_ROOT_FILES:
                offenders[relative_path.as_posix()] = f'unexpected root file={root_entry}'
            continue

        if root_entry not in ALLOWED_EXAMPLES_ROOT_DIRS:
            offenders[relative_path.as_posix()] = f'unexpected root directory={root_entry}'
            continue

        forbidden_hits = sorted(FORBIDDEN_EXAMPLES_PATH_PARTS.intersection(parts[1:]))
        if forbidden_hits:
            offenders[relative_path.as_posix()] = f'forbidden path parts={forbidden_hits}'

    assert offenders == {}


def test_data_platform_support_directories_are_private_or_cataloged_public_groups() -> None:
    root = repository_root()
    public_group_dirs = {
        (Path(example_path).parts[2], Path(example_path).parts[3])
        for example_path in DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS
        if len(Path(example_path).parts) > 4
    }

    offenders = {}
    for relative_path in _tracked_examples_paths(root):
        parts = relative_path.parts
        if parts[:2] != ('examples', 'data_platform') or len(parts) < 4:
            continue

        leaf = parts[2]
        if leaf.startswith('_'):
            continue

        child = parts[3]
        child_path = root / 'examples' / 'data_platform' / leaf / child
        if not child_path.is_dir():
            continue

        key = (leaf, child)
        if (
            child.startswith('_')
            or key in public_group_dirs
            or key in APPROVED_DATA_PLATFORM_FIXTURE_ROOTS
        ):
            continue

        offenders[f'examples/data_platform/{leaf}/{child}'] = (
            'support directories must be private or cataloged public groups'
        )

    assert offenders == {}


def test_examples_index_public_catalog_projection_matches_catalog() -> None:
    root = repository_root()
    index = (root / 'examples' / 'index.md').read_text(encoding='utf-8')

    expected = (
        f'{PUBLIC_CATALOG_PROJECTION_START}\n'
        '\n'
        f'{render_public_catalog_projection()}\n'
        '\n'
        f'{PUBLIC_CATALOG_PROJECTION_END}'
    )

    assert (
        _extract_markdown_block(
            index,
            PUBLIC_CATALOG_PROJECTION_START,
            PUBLIC_CATALOG_PROJECTION_END,
        )
        == expected
    )


def test_examples_index_notebook_catalog_projection_matches_catalog() -> None:
    root = repository_root()
    index = (root / 'examples' / 'index.md').read_text(encoding='utf-8')

    expected = (
        f'{NOTEBOOK_CATALOG_PROJECTION_START}\n'
        '\n'
        f'{render_notebook_catalog_projection()}\n'
        '\n'
        f'{NOTEBOOK_CATALOG_PROJECTION_END}'
    )

    assert (
        _extract_markdown_block(
            index,
            NOTEBOOK_CATALOG_PROJECTION_START,
            NOTEBOOK_CATALOG_PROJECTION_END,
        )
        == expected
    )


def test_examples_index_notebook_paths_stay_in_notebook_projection() -> None:
    root = repository_root()
    index = (root / 'examples' / 'index.md').read_text(encoding='utf-8')
    notebook_block = _extract_markdown_block(
        index,
        NOTEBOOK_CATALOG_PROJECTION_START,
        NOTEBOOK_CATALOG_PROJECTION_END,
    )
    index_without_notebook_block = index.replace(notebook_block, '')

    offenders = tuple(
        notebook_path.removeprefix('examples/')
        for notebook_path in PUBLIC_NOTEBOOK_PATHS
        if notebook_path.removeprefix('examples/') in index_without_notebook_block
    )

    assert offenders == ()


def test_examples_index_public_paths_stay_in_generated_catalog_projections() -> None:
    root = repository_root()
    index = (root / 'examples' / 'index.md').read_text(encoding='utf-8')
    public_block = _extract_markdown_block(
        index,
        PUBLIC_CATALOG_PROJECTION_START,
        PUBLIC_CATALOG_PROJECTION_END,
    )
    notebook_block = _extract_markdown_block(
        index,
        NOTEBOOK_CATALOG_PROJECTION_START,
        NOTEBOOK_CATALOG_PROJECTION_END,
    )
    index_without_catalog_blocks = index.replace(public_block, '').replace(notebook_block, '')

    offenders = tuple(
        example_path.removeprefix('examples/')
        for example_path in PUBLIC_EXAMPLE_PATHS
        if example_path.removeprefix('examples/') in index_without_catalog_blocks
    )

    assert offenders == ()


def test_examples_readme_proof_matrix_matches_catalog() -> None:
    root = repository_root()
    readme = (root / 'examples' / 'README.md').read_text(encoding='utf-8')

    expected = (
        f'{README_PROOF_MATRIX_START}\n'
        '\n'
        f'{render_catalog_proof_matrix_projection()}\n'
        '\n'
        f'{README_PROOF_MATRIX_END}'
    )

    assert (
        _extract_markdown_block(readme, README_PROOF_MATRIX_START, README_PROOF_MATRIX_END)
        == expected
    )


def test_examples_readme_does_not_duplicate_public_catalog_paths() -> None:
    root = repository_root()
    readme = (root / 'examples' / 'README.md').read_text(encoding='utf-8')

    offenders = tuple(
        example_path.removeprefix('examples/')
        for example_path in PUBLIC_EXAMPLE_PATHS
        if example_path.removeprefix('examples/') in readme
    )

    assert offenders == ()


def test_examples_catalog_governance_is_stable_maintenance_contract() -> None:
    root = repository_root()
    text = (root / 'examples' / 'catalog-governance.md').read_text(encoding='utf-8')

    offenders = tuple(
        heading for heading in CATALOG_GOVERNANCE_PROGRESS_HEADINGS if heading in text
    )

    assert offenders == ()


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


def test_cataloged_public_examples_use_module_derived_output_scope() -> None:
    root = repository_root()

    offenders = {}
    for example_path in PUBLIC_EXAMPLE_PATHS:
        module = ast.parse((root / example_path).read_text(encoding='utf-8'))
        imports_direct_output = any(
            isinstance(node, ast.ImportFrom)
            and node.module == 'examples._runtime.output'
            and any(alias.name == 'example_output' for alias in node.names)
            for node in module.body
        )
        calls_direct_output = any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == 'example_output'
            for node in ast.walk(module)
        )
        if imports_direct_output or calls_direct_output:
            offenders[example_path] = {
                'imports_example_output': imports_direct_output,
                'calls_example_output': calls_direct_output,
            }

    assert offenders == {}


def test_data_platform_catalog_declares_disjoint_proof_kinds() -> None:
    _assert_no_duplicates('payload examples', DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS)
    _assert_no_duplicates('exit-code examples', DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS)
    _assert_no_duplicates('runnable examples', DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS)
    _assert_no_duplicates('spec-source examples', DATA_PLATFORM_SPEC_SOURCE_PATHS)
    _assert_no_duplicates('public examples', DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS)

    payload = set(DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS)
    exit_code = set(DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS)
    e2e = {DATA_PLATFORM_E2E_EXAMPLE_PATH}
    spec_source = set(DATA_PLATFORM_SPEC_SOURCE_PATHS)

    assert len(payload | exit_code | e2e | spec_source) == (
        len(payload) + len(exit_code) + len(e2e) + len(spec_source)
    )
    assert (
        *DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS,
        *DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
    ) == DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS
    assert set(DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS) == payload | exit_code | e2e | spec_source


def test_public_example_catalog_declares_disjoint_proof_kinds() -> None:
    _assert_no_duplicates('payload examples', PUBLIC_PAYLOAD_EXAMPLE_PATHS)
    _assert_no_duplicates('exit-code examples', PUBLIC_EXIT_CODE_EXAMPLE_PATHS)
    _assert_no_duplicates('spec-source examples', PUBLIC_SPEC_SOURCE_PATHS)
    _assert_no_duplicates('public examples', PUBLIC_EXAMPLE_PATHS)

    payload = set(PUBLIC_PAYLOAD_EXAMPLE_PATHS)
    exit_code = set(PUBLIC_EXIT_CODE_EXAMPLE_PATHS)
    spec_source = set(PUBLIC_SPEC_SOURCE_PATHS)

    assert len(payload | exit_code | spec_source) == (
        len(payload) + len(exit_code) + len(spec_source)
    )
    assert set(PUBLIC_EXAMPLE_PATHS) == payload | exit_code | spec_source


def test_structured_example_catalog_derives_public_path_sets() -> None:
    root = repository_root()

    assert tuple(entry.path for entry in EXAMPLE_CATALOG) == PUBLIC_EXAMPLE_PATHS
    assert (
        tuple(entry.path for entry in EXAMPLE_CATALOG if entry.proof_kind == 'payload')
        == PUBLIC_PAYLOAD_EXAMPLE_PATHS
    )
    assert (
        tuple(entry.path for entry in EXAMPLE_CATALOG if entry.proof_kind == 'exit-code')
        == PUBLIC_EXIT_CODE_EXAMPLE_PATHS
    )
    assert (
        tuple(entry.path for entry in EXAMPLE_CATALOG if entry.proof_kind == 'spec-source')
        == PUBLIC_SPEC_SOURCE_PATHS
    )
    assert (
        tuple(entry.path for entry in EXAMPLE_CATALOG if entry.default_sweep)
        == DEFAULT_EXAMPLE_PATHS
    )
    assert (
        tuple(
            entry.path
            for entry in EXAMPLE_CATALOG
            if entry.subject == 'data_platform' and entry.data_platform_workflow
        )
        == DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS
    )
    assert tuple(
        entry.path
        for entry in EXAMPLE_CATALOG
        if entry.subject == 'data_platform' and entry.e2e_opt_in
    ) == (DATA_PLATFORM_E2E_EXAMPLE_PATH,)

    offenders = {}
    for entry in EXAMPLE_CATALOG:
        path = Path(entry.path)
        if not entry.support_boundary:
            offenders[entry.path] = 'missing support boundary'
        elif path.parts[0] != 'examples':
            offenders[entry.path] = 'outside examples'
        elif entry.subject == 'data_platform' and path.parts[2] != entry.leaf:
            offenders[entry.path] = f'leaf={entry.leaf}'
        elif entry.subject == 'core' and path.parts[1] != 'core':
            offenders[entry.path] = 'outside core'
        elif entry.subject == 'pipeline_dsl' and path.parts[1] != 'pipeline_dsl':
            offenders[entry.path] = 'outside pipeline_dsl'
        elif not (root / path).exists():
            offenders[entry.path] = 'missing file'

    assert offenders == {}


def test_notebook_catalog_declares_interactive_references() -> None:
    root = repository_root()

    assert tuple(entry.path for entry in NOTEBOOK_CATALOG) == PUBLIC_NOTEBOOK_PATHS
    assert (
        tuple(entry.reference_example_path for entry in NOTEBOOK_CATALOG)
        == PUBLIC_NOTEBOOK_REFERENCE_EXAMPLE_PATHS
    )
    assert set(PUBLIC_NOTEBOOK_PATHS).isdisjoint(PUBLIC_EXAMPLE_PATHS)

    offenders = {}
    examples_by_path = {entry.path: entry for entry in EXAMPLE_CATALOG}
    for entry in NOTEBOOK_CATALOG:
        path = Path(entry.path)
        reference = examples_by_path.get(entry.reference_example_path)
        if not entry.support_boundary:
            offenders[entry.path] = 'missing support boundary'
        elif path.parts[0] != 'examples':
            offenders[entry.path] = 'outside examples'
        elif entry.subject not in ('core', 'pipeline_dsl'):
            offenders[entry.path] = f'subject={entry.subject}'
        elif path.parts[1] != entry.subject:
            offenders[entry.path] = f'path subject={path.parts[1]}'
        elif path.parts[2] != 'notebooks':
            offenders[entry.path] = 'outside notebooks directory'
        elif path.suffix != '.ipynb':
            offenders[entry.path] = 'not a notebook'
        elif not (root / path).exists():
            offenders[entry.path] = 'missing file'
        elif reference is None:
            offenders[entry.path] = f'unknown reference={entry.reference_example_path}'
        elif reference.subject != entry.subject:
            offenders[entry.path] = f'reference subject={reference.subject}'
        elif reference.leaf != entry.leaf:
            offenders[entry.path] = f'reference leaf={reference.leaf}'
        elif not (root / entry.reference_example_path).exists():
            offenders[entry.path] = f'missing reference={entry.reference_example_path}'

    assert offenders == {}


def test_cataloged_notebooks_are_clean_interactive_references() -> None:
    root = repository_root()

    offenders = {}
    for notebook_path in PUBLIC_NOTEBOOK_PATHS:
        data = load_json_document_file(root / notebook_path)
        assert isinstance(data, dict)
        code_cells = [cell for cell in data.get('cells', []) if cell.get('cell_type') == 'code']
        outputs = sum(len(cell.get('outputs', ())) for cell in code_cells)
        executed = sum(cell.get('execution_count') is not None for cell in code_cells)
        kernelspec = data.get('metadata', {}).get('kernelspec', {}).get('name')
        source_text = '\n'.join(''.join(cell.get('source', ())) for cell in data.get('cells', []))
        obsolete_hits = tuple(term for term in OBSOLETE_NOTEBOOK_TERMS if term in source_text)
        forbidden_hits = {
            term: reason
            for term, reason in FORBIDDEN_NOTEBOOK_SOURCE_TERMS.items()
            if term in source_text
        }
        if outputs or executed or kernelspec != 'python3' or obsolete_hits or forbidden_hits:
            offenders[notebook_path] = {
                'outputs': outputs,
                'executed': executed,
                'kernelspec': kernelspec,
                'obsolete_hits': obsolete_hits,
                'forbidden_hits': forbidden_hits,
            }

    assert offenders == {}


def test_hello_di_notebook_keeps_current_quickstart_contract() -> None:
    root = repository_root()
    data = load_json_document_file(root / HELLO_DI_NOTEBOOK_PATH)
    assert isinstance(data, dict)
    source_text = '\n'.join(''.join(cell.get('source', ())) for cell in data.get('cells', []))

    missing_terms = tuple(term for term in HELLO_DI_REQUIRED_TERMS if term not in source_text)
    heading_positions = tuple(source_text.find(heading) for heading in HELLO_DI_ERROR_HEADINGS)

    offenders = {}
    if missing_terms:
        offenders['missing_terms'] = missing_terms
    if any(position < 0 for position in heading_positions):
        offenders['missing_headings'] = {
            heading: position
            for heading, position in zip(HELLO_DI_ERROR_HEADINGS, heading_positions, strict=True)
            if position < 0
        }
    elif heading_positions != tuple(sorted(heading_positions)):
        offenders['heading_order'] = dict(
            zip(HELLO_DI_ERROR_HEADINGS, heading_positions, strict=True)
        )

    assert offenders == {}


def test_cataloged_notebooks_reference_current_authority_patterns() -> None:
    root = repository_root()

    offenders = {}
    for entry in NOTEBOOK_CATALOG:
        data = load_json_document_file(root / entry.path)
        assert isinstance(data, dict)
        source_text = '\n'.join(''.join(cell.get('source', ())) for cell in data.get('cells', []))
        required_terms = (
            entry.reference_example_path,
            *NOTEBOOK_REQUIRED_SOURCE_TERMS_BY_PATH.get(entry.path, ()),
        )
        missing_terms = tuple(term for term in required_terms if term not in source_text)
        if missing_terms:
            offenders[entry.path] = missing_terms

    assert offenders == {}


def test_cataloged_notebook_code_cells_are_static_python() -> None:
    root = repository_root()

    offenders = {}
    for notebook_path in PUBLIC_NOTEBOOK_PATHS:
        data = load_json_document_file(root / notebook_path)
        assert isinstance(data, dict)
        for cell_index, cell in enumerate(data.get('cells', ()), start=1):
            if not isinstance(cell, dict) or cell.get('cell_type') != 'code':
                continue

            source = _notebook_cell_source(cell)
            forbidden_lines = {
                line_number: line.strip()
                for line_number, line in enumerate(source.splitlines(), start=1)
                if line.strip().startswith(NOTEBOOK_FORBIDDEN_CODE_CELL_LINE_PREFIXES)
            }

            syntax_error = None
            try:
                ast.parse(source, filename=f'{notebook_path}:cell-{cell_index}')
            except SyntaxError as exc:
                syntax_error = {
                    'line': exc.lineno,
                    'offset': exc.offset,
                    'message': exc.msg,
                }

            if forbidden_lines or syntax_error:
                offenders.setdefault(notebook_path, {})[f'cell-{cell_index}'] = {
                    'forbidden_lines': forbidden_lines,
                    'syntax_error': syntax_error,
                }

    assert offenders == {}


def test_public_entrypoint_contracts_match_proof_kind() -> None:
    root = repository_root()

    expected_main_returns = dict.fromkeys(PUBLIC_PAYLOAD_EXAMPLE_PATHS, 'dict[str, object]')
    expected_main_returns.update(dict.fromkeys(PUBLIC_EXIT_CODE_EXAMPLE_PATHS, 'int'))

    offenders = {}
    for example_path, expected_return in expected_main_returns.items():
        module = ast.parse((root / example_path).read_text(encoding='utf-8'))
        main_functions = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == 'main'
        ]
        annotation = (
            ast.unparse(main_functions[0].returns)
            if len(main_functions) == 1 and main_functions[0].returns
            else '<missing>'
        )
        if len(main_functions) != 1 or annotation != expected_return:
            offenders[example_path] = {
                'main_functions': len(main_functions),
                'annotation': annotation,
                'expected': expected_return,
            }

    for example_path in PUBLIC_SPEC_SOURCE_PATHS:
        module = ast.parse((root / example_path).read_text(encoding='utf-8'))
        main_functions = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == 'main'
        ]
        spec_builders = [
            node.name
            for node in module.body
            if isinstance(node, ast.FunctionDef)
            and node.name.startswith('build_')
            and node.name.endswith('_spec')
        ]
        if main_functions or not spec_builders:
            offenders[example_path] = {
                'main_functions': len(main_functions),
                'spec_builders': spec_builders,
                'expected': 'spec-source without main',
            }

    assert offenders == {}


def test_data_platform_public_entrypoints_have_leaf_readmes() -> None:
    root = repository_root()

    offenders = {}
    for example_path in DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS:
        parts = Path(example_path).parts
        if parts[:2] != ('examples', 'data_platform') or len(parts) < 3:
            offenders[example_path] = 'not under examples/data_platform/<leaf>'
            continue
        readme = root / 'examples' / 'data_platform' / parts[2] / 'README.md'
        if not readme.exists():
            offenders[example_path] = readme.relative_to(root).as_posix()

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
