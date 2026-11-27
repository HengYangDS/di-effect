"""Static notebook reference contracts, distinct from executable example proof."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import pytest

from examples.example_catalog import EXAMPLE_CATALOG
from examples.example_catalog import NOTEBOOK_CATALOG
from examples.example_catalog import PUBLIC_EXAMPLE_PATHS
from examples.example_catalog import PUBLIC_NOTEBOOK_PATHS
from examples.example_catalog import PUBLIC_NOTEBOOK_REFERENCE_EXAMPLE_PATHS
from tests._factories import repository_root
from tests._json import load_json_document_file

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

OBSOLETE_NOTEBOOK_TERMS = (
    "fluent API",
    "Production-Ready",
    "production-ready",
    "production monitoring",
    "Production Readiness",
    "Production Code",
    "ready for production",
    "Click to see solution",
    "Solution:",
)

FORBIDDEN_NOTEBOOK_SOURCE_TERMS = {
    "from di_effect_core.injector import Injector": "noncanonical injector import",
    "from di_effect_data.pipeline.steps import": "noncanonical pipeline import",
    "di_effect_data.runtime.context": "retired pipeline runtime context import",
    "._registry": "private implementation state",
    "_registry._bindings": "private implementation state",
    "ModuleNotFoundError": "local environment troubleshooting",
    "pip install -e": "local package installation hint",
    "Completed 01-03 notebooks": "obsolete notebook sequence label",
}

NOTEBOOK_FORBIDDEN_CODE_CELL_LINE_PREFIXES = ("%", "!")

HELLO_DI_NOTEBOOK_PATH = "examples/core/notebooks/quickstart/hello-di.ipynb"

HELLO_DI_REQUIRED_TERMS = (
    "from di_effect_core.injector.variants.core import Injector",
    "examples/core/dependency_injection/injector_basics.py",
)

HELLO_DI_ERROR_HEADINGS = (
    "### Error 1: Missing Registration",
    "### Error 2: Annotation Points At The Wrong Service",
    "### Error 3: Circular Dependencies",
)

NOTEBOOK_REQUIRED_SOURCE_TERMS_BY_PATH = {
    "examples/core/notebooks/quickstart/result-patterns.ipynb": (
        "examples/core/results/result_patterns.py",
        "from di_effect_core.result.outcomes import Failure",
        ".flat_map(validate_positive)",
    ),
    "examples/pipeline_dsl/notebooks/quickstart/first-pipeline.ipynb": (
        "examples/pipeline_dsl/pipeline_hello_world.py",
        "from di_effect_core.markers.injection import Param",
        "run_pipeline_locally(spec, overrides=",
    ),
    "examples/pipeline_dsl/notebooks/quickstart/runtime-patterns.ipynb": (
        "examples/pipeline_dsl/spec_plan_runner.py",
        "compile_pipeline(spec)",
        "DEFAULT_PIPELINE_RUNNER.run_plan(plan, overrides=",
    ),
}

# ============================================================================
# Private Helpers
# ============================================================================


def _notebook_cell_source(cell: dict[str, object]) -> str:
    source = cell.get("source", ())
    if isinstance(source, str):
        return source
    return "".join(str(part) for part in source)


# ============================================================================
# Tests
# ============================================================================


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
            offenders[entry.path] = "missing support boundary"
        elif path.parts[0] != "examples":
            offenders[entry.path] = "outside examples"
        elif entry.subject not in ("core", "pipeline_dsl"):
            offenders[entry.path] = f"subject={entry.subject}"
        elif path.parts[1] != entry.subject:
            offenders[entry.path] = f"path subject={path.parts[1]}"
        elif path.parts[2] != "notebooks":
            offenders[entry.path] = "outside notebooks directory"
        elif path.suffix != ".ipynb":
            offenders[entry.path] = "not a notebook"
        elif not (root / path).exists():
            offenders[entry.path] = "missing file"
        elif reference is None:
            offenders[entry.path] = f"unknown reference={entry.reference_example_path}"
        elif reference.subject != entry.subject:
            offenders[entry.path] = f"reference subject={reference.subject}"
        elif reference.leaf != entry.leaf:
            offenders[entry.path] = f"reference leaf={reference.leaf}"
        elif not (root / entry.reference_example_path).exists():
            offenders[entry.path] = f"missing reference={entry.reference_example_path}"

    assert offenders == {}


def test_cataloged_notebooks_are_clean_interactive_references() -> None:
    root = repository_root()

    offenders = {}
    for notebook_path in PUBLIC_NOTEBOOK_PATHS:
        data = load_json_document_file(root / notebook_path)
        assert isinstance(data, dict)
        code_cells = [cell for cell in data.get("cells", []) if cell.get("cell_type") == "code"]
        outputs = sum(len(cell.get("outputs", ())) for cell in code_cells)
        executed = sum(cell.get("execution_count") is not None for cell in code_cells)
        kernelspec = data.get("metadata", {}).get("kernelspec", {}).get("name")
        source_text = "\n".join("".join(cell.get("source", ())) for cell in data.get("cells", []))
        obsolete_hits = tuple(term for term in OBSOLETE_NOTEBOOK_TERMS if term in source_text)
        forbidden_hits = {
            term: reason
            for term, reason in FORBIDDEN_NOTEBOOK_SOURCE_TERMS.items()
            if term in source_text
        }
        if outputs or executed or kernelspec != "python3" or obsolete_hits or forbidden_hits:
            offenders[notebook_path] = {
                "outputs": outputs,
                "executed": executed,
                "kernelspec": kernelspec,
                "obsolete_hits": obsolete_hits,
                "forbidden_hits": forbidden_hits,
            }

    assert offenders == {}


def test_hello_di_notebook_keeps_current_quickstart_contract() -> None:
    root = repository_root()
    data = load_json_document_file(root / HELLO_DI_NOTEBOOK_PATH)
    assert isinstance(data, dict)
    source_text = "\n".join("".join(cell.get("source", ())) for cell in data.get("cells", []))

    missing_terms = tuple(term for term in HELLO_DI_REQUIRED_TERMS if term not in source_text)
    heading_positions = tuple(source_text.find(heading) for heading in HELLO_DI_ERROR_HEADINGS)

    offenders = {}
    if missing_terms:
        offenders["missing_terms"] = missing_terms
    if any(position < 0 for position in heading_positions):
        offenders["missing_headings"] = {
            heading: position
            for heading, position in zip(HELLO_DI_ERROR_HEADINGS, heading_positions, strict=True)
            if position < 0
        }
    elif heading_positions != tuple(sorted(heading_positions)):
        offenders["heading_order"] = dict(
            zip(HELLO_DI_ERROR_HEADINGS, heading_positions, strict=True)
        )

    assert offenders == {}


def test_cataloged_notebooks_reference_current_authority_patterns() -> None:
    root = repository_root()

    offenders = {}
    for entry in NOTEBOOK_CATALOG:
        data = load_json_document_file(root / entry.path)
        assert isinstance(data, dict)
        source_text = "\n".join("".join(cell.get("source", ())) for cell in data.get("cells", []))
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
        for cell_index, cell in enumerate(data.get("cells", ()), start=1):
            if not isinstance(cell, dict) or cell.get("cell_type") != "code":
                continue

            source = _notebook_cell_source(cell)
            forbidden_lines = {
                line_number: line.strip()
                for line_number, line in enumerate(source.splitlines(), start=1)
                if line.strip().startswith(NOTEBOOK_FORBIDDEN_CODE_CELL_LINE_PREFIXES)
            }

            syntax_error = None
            try:
                ast.parse(source, filename=f"{notebook_path}:cell-{cell_index}")
            except SyntaxError as exc:
                syntax_error = {
                    "line": exc.lineno,
                    "offset": exc.offset,
                    "message": exc.msg,
                }

            if forbidden_lines or syntax_error:
                offenders.setdefault(notebook_path, {})[f"cell-{cell_index}"] = {
                    "forbidden_lines": forbidden_lines,
                    "syntax_error": syntax_error,
                }

    assert offenders == {}
