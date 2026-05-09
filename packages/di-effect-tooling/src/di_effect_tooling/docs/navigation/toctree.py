#!/usr/bin/env python
"""Generate a complete docs toctree for linkcheck inputs."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import check_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Bootstrap
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_ROOT = ROOT / 'docs'
OUTPUT_PATH = DOCS_ROOT / '_generated' / 'all_docs.rst'
EXCLUDE_DIRS = {
    '_autosummary',
    '_build',
    '_generated',
    '_meta',
    '_static',
    '_templates',
}
EXCLUDE_FILES = {
    Path('index.rst'),
    Path('studies/creative_mode_template.md'),
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate docs toctree for linkcheck.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check without writing output.'),
    output_path: Optional[str] = typer.Option(
        None,
        '--output-path',
        help='Override output path (defaults to docs/_generated/all_docs.rst).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_docs() -> List[str]:
    docnames: List[str] = []
    for path in resolve_doc_paths(
        DOCS_ROOT,
        repo_root=ROOT,
        extensions=('.md', '.rst'),
        skip_parts=set(DEFAULT_SKIP_PARTS).union(EXCLUDE_DIRS),
    ):
        rel = path.relative_to(DOCS_ROOT)
        if rel in EXCLUDE_FILES:
            continue
        docnames.append(rel.with_suffix('').as_posix())
    return sorted(set(docnames))


def _build_toctree(docnames: List[str]) -> str:
    lines = [
        'All Docs',
        '========',
        '',
        '.. toctree::',
        '   :maxdepth: 1',
        '',
    ]
    lines.extend(f'   ../{name}' for name in docnames)
    lines.append('')
    return '\n'.join(lines)


def _resolve_output_path(raw: Optional[str]) -> Path:
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else ROOT / path
    return OUTPUT_PATH


def _check_toctree(path: Path, content: str) -> int:
    return check_artifact_projections(
        [text_artifact_projection(ROOT, path, content)],
        report=ArtifactCheckReport(
            success_message='Docs toctree is up to date.',
            failure_message='Docs toctree is out of date. Run di-effect docs toctree.',
        ),
    )


def _run(args: DynamicValue) -> int:
    docnames = _iter_docs()
    output_path = _resolve_output_path(args.output_path)
    content = _build_toctree(docnames)
    return run_artifact_sync(
        [text_artifact_projection(ROOT, output_path, content, label=f'{len(docnames)} entries')],
        check=bool(args.check),
        report=ArtifactCheckReport(
            success_message='Docs toctree is up to date.',
            failure_message='Docs toctree is out of date. Run di-effect docs toctree.',
        ),
        write_message='Generated {path} with {label}',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
