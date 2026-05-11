"""Generate a bundled guidelines markdown file from rules/guidelines."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import check_artifact_projections
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT = repo_root()
GUIDELINES_ROOT = REPO_ROOT / 'rules' / 'guidelines'
APPENDIX_ROOT = GUIDELINES_ROOT / 'appendices'
DEFAULT_OUTPUT_PATH = REPO_ROOT / DOCS_ARTIFACTS.guidelines_full_markdown
MAIN_FILES = [
    GUIDELINES_ROOT / 'scope_boundary.md',
    GUIDELINES_ROOT / 'quick_reference.md',
    GUIDELINES_ROOT / 'decision_lookup.md',
    GUIDELINES_ROOT / 'implementation_reference.md',
    GUIDELINES_ROOT / 'context_rationale.md',
    GUIDELINES_ROOT / 'advanced_topics.md',
    GUIDELINES_ROOT / 'quality_assurance.md',
]
APPENDIX_FILES = [
    APPENDIX_ROOT / 'python_portability_matrix.md',
    APPENDIX_ROOT / 'artifact_paths.md',
    APPENDIX_ROOT / 'operational_flags_and_commands.md',
    APPENDIX_ROOT / 'ssot_reference_map.md',
    APPENDIX_ROOT / 'project_example_snippets.md',
    APPENDIX_ROOT / 'full_decision_matrix_reference.md',
    APPENDIX_ROOT / 'glossary.md',
]
TAIL_FILES = [
    GUIDELINES_ROOT / 'metadata.md',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate bundled guidelines markdown.', add_completion=False)

CHECK_OPTION = check_option(help_text='Check without writing output.')

OUTPUT_PATH_OPTION = typer.Option(
    None,
    '--output-path',
    help=f'Override output path (defaults to {DOCS_ARTIFACTS.guidelines_full_markdown}).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = CHECK_OPTION,
    output_path: Optional[str] = OUTPUT_PATH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or validate the bundled guidelines markdown."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_output_path(raw: object) -> Path:
    raw_text = str(raw or '').strip()
    if raw_text and raw_text != '.':
        path = Path(raw_text)
        return path if path.is_absolute() else REPO_ROOT / path
    return DEFAULT_OUTPUT_PATH


def _validate_sources(paths: Sequence[Path]) -> Optional[int]:
    missing = [path for path in paths if not path.exists()]
    if not missing:
        return None
    for path in missing:
        emit_line(f'Missing guidelines source: {path}')
    return 1


def _shift_headings(text: str, shift: int = 1) -> str:
    lines: List[str] = []
    in_fence = False
    for line in text.splitlines():
        current = line
        if re.match(r'^\s*(```|~~~)', line):
            in_fence = not in_fence
        match = re.match(r'^(#{1,6})(\s+.*)$', line) if not in_fence else None
        if match is not None:
            level = len(match.group(1))
            bumped = min(6, level + shift)
            current = '#' * bumped + match.group(2)
        lines.append(current)
    return '\n'.join(lines).strip()


def _read_section(path: Path) -> str:
    return _shift_headings(read_text(path, encoding='utf-8'), shift=1)


def _build_bundle(paths: Sequence[Path]) -> str:
    header = [
        '# Development Guidelines (Bundle)',
        '',
        '> Generated from `rules/guidelines/` for offline reading.',
        '> Canonical entry point: `rules/guidelines.md`.',
        '',
    ]
    sections = ['\n'.join(header)]
    for path in paths:
        sections.append(_read_section(path))
    return '\n\n'.join(sections).rstrip() + '\n'


def _check_bundle(output_path: Path, content: str) -> int:
    return check_artifact_projections(
        [text_artifact_projection(REPO_ROOT, output_path, content)],
        report=ArtifactCheckReport(
            success_message='Guidelines bundle is up to date.',
            failure_message='Guidelines bundle is out of date. Run generate_guidelines_bundle.',
        ),
    )


def _run(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    paths = [*MAIN_FILES, *APPENDIX_FILES, *TAIL_FILES]
    missing = _validate_sources(paths)
    if missing:
        return missing
    output_path = _resolve_output_path(namespace_optional_str(runtime_args, 'output_path'))
    content = _build_bundle(paths)
    return run_artifact_sync(
        [text_artifact_projection(REPO_ROOT, output_path, content, label=f'{len(paths)} sections')],
        check=namespace_bool(runtime_args, 'check'),
        report=ArtifactCheckReport(
            success_message='Guidelines bundle is up to date.',
            failure_message='Guidelines bundle is out of date. Run generate_guidelines_bundle.',
        ),
        write_message='Generated {path} with {label}',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
