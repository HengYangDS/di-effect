"""Examples documentation projection helpers.

Responsibility:
    Render catalog-backed documentation blocks for the examples owner surface.
Usage:
    Import render_public_catalog_projection from examples documentation tests.
Boundary:
    Markdown projection only; example_catalog owns executable inventory facts.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence

from di_effect_tooling.workflow.execution.example_catalog import EXAMPLE_CATALOG
from di_effect_tooling.workflow.execution.example_catalog import NOTEBOOK_CATALOG
from di_effect_tooling.workflow.execution.example_catalog import ExampleCatalogEntry
from di_effect_tooling.workflow.execution.example_catalog import NotebookCatalogEntry

# ============================================================================
# Types and Constants
# ============================================================================

_WORKFLOW_LABEL_ORDER = (
    'default',
    'data-platform',
    'opt-in e2e',
    'spec source',
    'focused',
)

# ============================================================================
# Public API
# ============================================================================


def render_public_catalog_projection(
    entries: Sequence[ExampleCatalogEntry] = EXAMPLE_CATALOG,
) -> str:
    """Render the public examples catalog as a Markdown table."""
    headers = ('Subject', 'Leaf', 'File', 'Module', 'Proof', 'Workflow', 'Boundary')
    rows = []
    for entry in entries:
        relpath = entry.path.removeprefix('examples/')
        rows.append(
            (
                f'`{entry.subject}`',
                f'`{entry.leaf}`',
                f'[`{relpath}`]({relpath})',
                f'`{_module_name(entry.path)}`',
                f'`{entry.proof_kind}`',
                _workflow_label(entry),
                entry.support_boundary,
            )
        )
    return '\n'.join(_format_markdown_table(headers, rows))


def render_catalog_proof_matrix_projection(
    entries: Sequence[ExampleCatalogEntry] = EXAMPLE_CATALOG,
) -> str:
    """Render a subject/leaf proof matrix from the examples catalog."""
    grouped: dict[tuple[str, str], list[ExampleCatalogEntry]] = {}
    for entry in entries:
        grouped.setdefault((entry.subject, entry.leaf), []).append(entry)

    headers = ('Subject', 'Leaf', 'Public entries', 'Proof kinds', 'Workflow lanes')
    rows = []
    for (subject, leaf), group in grouped.items():
        rows.append(
            (
                f'`{subject}`',
                f'`{leaf}`',
                str(len(group)),
                _unique_join(entry.proof_kind for entry in group),
                _unique_join(_ordered_workflow_labels(group)),
            )
        )
    return '\n'.join(_format_markdown_table(headers, rows, align_right=frozenset({2})))


def render_notebook_catalog_projection(
    entries: Sequence[NotebookCatalogEntry] = NOTEBOOK_CATALOG,
) -> str:
    """Render the interactive notebook catalog as a Markdown table."""
    headers = ('Subject', 'Leaf', 'Notebook', 'Executable authority', 'Boundary')
    rows = []
    for entry in entries:
        notebook_relpath = entry.path.removeprefix('examples/')
        reference_relpath = entry.reference_example_path.removeprefix('examples/')
        rows.append(
            (
                f'`{entry.subject}`',
                f'`{entry.leaf}`',
                f'[`{notebook_relpath}`]({notebook_relpath})',
                f'[`{reference_relpath}`]({reference_relpath})',
                entry.support_boundary,
            )
        )
    return '\n'.join(_format_markdown_table(headers, rows))


# ============================================================================
# Private Helpers
# ============================================================================


def _module_name(path: str) -> str:
    return path.removesuffix('.py').replace('/', '.')


def _workflow_label(entry: ExampleCatalogEntry) -> str:
    return ', '.join(_workflow_labels(entry)) or 'focused'


def _workflow_labels(entry: ExampleCatalogEntry) -> tuple[str, ...]:
    labels = []
    if entry.default_sweep:
        labels.append('default')
    if entry.data_platform_workflow:
        labels.append('data-platform')
    if entry.e2e_opt_in:
        labels.append('opt-in e2e')
    if entry.proof_kind == 'spec-source':
        labels.append('spec source')
    if not labels:
        labels.append('focused')
    return tuple(labels)


def _unique_join(values: Iterable[object]) -> str:
    seen = []
    for value in values:
        text = str(value)
        if text not in seen:
            seen.append(text)
    return ', '.join(f'`{value}`' for value in seen)


def _ordered_workflow_labels(entries: Sequence[ExampleCatalogEntry]) -> tuple[str, ...]:
    labels = {label for entry in entries for label in _workflow_labels(entry)}
    ordered = [label for label in _WORKFLOW_LABEL_ORDER if label in labels]
    ordered.extend(sorted(labels.difference(_WORKFLOW_LABEL_ORDER)))
    return tuple(ordered)


def _format_markdown_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    *,
    align_right: frozenset[int] = frozenset(),
) -> list[str]:
    widths = [len(value) for value in headers]
    for row in rows:
        widths = [max(width, len(value)) for width, value in zip(widths, row, strict=False)]
    lines = [_format_markdown_row(headers, widths, align_right=frozenset())]
    lines.append(_format_markdown_separator(widths, align_right=align_right))
    lines.extend(_format_markdown_row(row, widths, align_right=align_right) for row in rows)
    return lines


def _format_markdown_separator(widths: Sequence[int], *, align_right: frozenset[int]) -> str:
    cells = []
    for index, width in enumerate(widths):
        if index in align_right:
            cells.append(f'{"-" * (width - 1)}:')
        else:
            cells.append('-' * width)
    return '| ' + ' | '.join(cells) + ' |'


def _format_markdown_row(
    values: Sequence[str],
    widths: Sequence[int],
    *,
    align_right: frozenset[int],
) -> str:
    cells = []
    for index, (value, width) in enumerate(zip(values, widths, strict=False)):
        if index in align_right:
            cells.append(value.rjust(width))
        else:
            cells.append(value.ljust(width))
    return '| ' + ' | '.join(cells) + ' |'
