"""Rules-root projection helpers for RepoOS ontology coverage.

Responsibility: render the rules surface-coverage block from canonical RepoOS ontology rows.
Usage: imported by RepoOS generation and agent-guide contract checks.
Boundary: bounded generated block replacement only; rules prose remains authored content.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.repo_ontology.loading import load_repo_ontology_strict
from di_effect_tooling.repo.runtime.markdown.structure import render_markdown_table_row

# ============================================================================
# Types and Constants
# ============================================================================

RULES_ROOT_PATH = Path('rules/README.md')
SURFACE_COVERAGE_MATRIX_START = '<!-- repoos:surface-coverage:start -->'
SURFACE_COVERAGE_MATRIX_END = '<!-- repoos:surface-coverage:end -->'
SURFACE_COVERAGE_TABLE_HEADER = (
    'Surface',
    'Subject',
    'Contract',
    'Transition',
    'Evidence',
    'Stop',
)

# ============================================================================
# Public API
# ============================================================================


def surface_coverage_rows(ontology: object) -> tuple[tuple[str, ...], ...]:
    """Return rules-root surface coverage rows for one loaded RepoOS ontology."""
    coverage_by_path = {
        entry.surface_path: entry for entry in getattr(ontology, 'surface_coverages', ())
    }
    return tuple(
        (
            surface.path,
            coverage.subject,
            '; '.join(str(value) for value in coverage.contracts),
            coverage.transition,
            '; '.join(str(value) for value in coverage.evidence),
            coverage.stop,
        )
        for surface in getattr(ontology, 'surface_roles', ())
        for coverage in (coverage_by_path.get(surface.path),)
        if coverage is not None
    )


def load_surface_coverage_rows(root: Path) -> tuple[tuple[str, ...], ...]:
    """Load RepoOS ontology and return rules-root surface coverage rows."""
    return surface_coverage_rows(load_repo_ontology_strict(root))


def render_surface_coverage_matrix(
    rows: tuple[tuple[str, ...], ...],
    *,
    header: tuple[str, ...] | None = None,
) -> str:
    """Render one bounded Markdown surface-coverage matrix."""
    active_header = SURFACE_COVERAGE_TABLE_HEADER if header is None else header
    separator = tuple('---' for _ in active_header)
    rendered = [
        SURFACE_COVERAGE_MATRIX_START,
        render_markdown_table_row(active_header),
        render_markdown_table_row(separator),
    ]
    rendered.extend(render_markdown_table_row(row) for row in rows)
    rendered.append(SURFACE_COVERAGE_MATRIX_END)
    return '\n'.join(rendered)


def render_rules_root_surface_coverage_matrix(root: Path) -> str:
    """Render the rules-root coverage matrix from the canonical RepoOS ontology."""
    return render_surface_coverage_matrix(load_surface_coverage_rows(root))


def build_rules_root_surface_coverage_document(root: Path) -> str | None:
    """Return ``rules/README.md`` with its generated surface-coverage block refreshed."""
    path = root / RULES_ROOT_PATH
    if not path.exists():
        return None
    return replace_surface_coverage_matrix(
        read_text(path, encoding='utf-8'),
        render_rules_root_surface_coverage_matrix(root),
    )


def replace_surface_coverage_matrix(text: str, replacement: str) -> str:
    """Replace the bounded surface-coverage block in one rules-root document."""
    try:
        start = text.index(SURFACE_COVERAGE_MATRIX_START)
        end = text.index(SURFACE_COVERAGE_MATRIX_END, start) + len(SURFACE_COVERAGE_MATRIX_END)
    except ValueError as exc:
        raise ValueError(
            'rules/README.md is missing the RepoOS surface coverage projection markers'
        ) from exc
    rendered = f'{text[:start]}{replacement.rstrip()}{text[end:]}'
    return rendered if rendered.endswith('\n') else f'{rendered}\n'
