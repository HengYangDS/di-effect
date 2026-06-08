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

from collections.abc import Sequence

from di_effect_tooling.workflow.execution.example_catalog import EXAMPLE_CATALOG
from di_effect_tooling.workflow.execution.example_catalog import ExampleCatalogEntry

# ============================================================================
# Public API
# ============================================================================


def render_public_catalog_projection(
    entries: Sequence[ExampleCatalogEntry] = EXAMPLE_CATALOG,
) -> str:
    """Render the public examples catalog as a Markdown table."""
    lines = [
        '| Subject | Leaf | File | Module | Proof | Workflow | Boundary |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for entry in entries:
        relpath = entry.path.removeprefix('examples/')
        lines.append(
            ' | '.join(
                (
                    f'| `{entry.subject}`',
                    f'`{entry.leaf}`',
                    f'[`{relpath}`]({relpath})',
                    f'`{_module_name(entry.path)}`',
                    f'`{entry.proof_kind}`',
                    _workflow_label(entry),
                    f'{entry.support_boundary} |',
                )
            )
        )
    return '\n'.join(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _module_name(path: str) -> str:
    return path.removesuffix('.py').replace('/', '.')


def _workflow_label(entry: ExampleCatalogEntry) -> str:
    labels = []
    if entry.default_sweep:
        labels.append('default')
    if entry.data_platform_workflow:
        labels.append('data-platform')
    if entry.e2e_opt_in:
        labels.append('opt-in e2e')
    if entry.proof_kind == 'spec-source':
        labels.append('spec source')
    return ', '.join(labels) or 'focused'
