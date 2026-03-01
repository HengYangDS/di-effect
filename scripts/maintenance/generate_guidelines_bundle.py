"""Generate a bundled guidelines markdown file from rules/guidelines."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = SCRIPT_ROOT
GUIDELINES_ROOT = ROOT / 'rules' / 'guidelines'
APPENDIX_ROOT = GUIDELINES_ROOT / 'appendices'
DEFAULT_OUTPUT_PATH = ROOT / 'var' / 'artifacts' / 'docs' / 'guidelines_full.md'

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
    APPENDIX_ROOT / 'compatibility_matrix.md',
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

CHECK_OPTION = typer.Option(False, '--check', help='Check without writing output.')
OUTPUT_PATH_OPTION = typer.Option(
    None,
    '--output-path',
    help='Override output path (defaults to var/artifacts/docs/guidelines_full.md).',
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
    """Generate or validate the bundled guidelines markdown.

    Args:
        ctx: Typer context.
        check: When True, validate the bundle without writing it.
        output_path: Optional override path for the bundle output.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(check=check, output_path=output_path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_output_path(raw: Optional[str]) -> Path:
    """Resolve the output path from the CLI argument.

    Args:
        raw: CLI value for the output path.

    Returns:
        Absolute output path for the bundle.
    """
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else ROOT / path
    return DEFAULT_OUTPUT_PATH


def _validate_sources(paths: Sequence[Path]) -> Optional[int]:
    """Validate that all guideline source files exist.

    Args:
        paths: Source files to validate.

    Returns:
        Exit code when missing sources are found, otherwise None.
    """
    missing = [path for path in paths if not path.exists()]
    if not missing:
        return None
    for path in missing:
        emit_line(f'Missing guidelines source: {path}')
    return 1


def _shift_headings(text: str, shift: int = 1) -> str:
    """Shift markdown heading levels by the requested amount.

    Args:
        text: Markdown content to modify.
        shift: Heading level increment.

    Returns:
        Markdown with adjusted heading levels.
    """
    lines: List[str] = []
    for line in text.splitlines():
        current = line
        match = re.match(r'^(#{1,6})(\s+.*)$', line)
        if match:
            level = len(match.group(1))
            bumped = min(6, level + shift)
            current = '#' * bumped + match.group(2)
        lines.append(current)
    return '\n'.join(lines).strip()


def _read_section(path: Path) -> str:
    """Read and normalize a guideline section.

    Args:
        path: Path to the markdown file.

    Returns:
        Section content with shifted headings.
    """
    return _shift_headings(read_text(path, encoding='utf-8'), shift=1)


def _build_bundle(paths: Sequence[Path]) -> str:
    """Build the bundled guidelines document.

    Args:
        paths: Ordered list of sections to include.

    Returns:
        Combined markdown content.
    """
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
    """Validate that the existing bundle matches the expected content.

    Args:
        output_path: Path to the current bundled guidelines file.
        content: Expected bundle content.

    Returns:
        Process exit code, where 0 is success.
    """
    if not output_path.exists():
        emit_line(f'Missing bundle at {output_path}.')
        return 1
    current = read_text(output_path, encoding='utf-8')
    if current != content:
        emit_line('Guidelines bundle is out of date. Run generate_guidelines_bundle.')
        return 1
    emit_line('Guidelines bundle is up to date.')
    return 0


def _run(args: SimpleNamespace) -> int:
    """Execute bundle generation or validation.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Process exit code, where 0 is success.
    """
    paths = [*MAIN_FILES, *APPENDIX_FILES, *TAIL_FILES]
    missing = _validate_sources(paths)
    if missing:
        return missing
    output_path = _resolve_output_path(args.output_path)
    content = _build_bundle(paths)
    if args.check:
        return _check_bundle(output_path, content)
    write_text(
        output_path,
        content,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    emit_line(f'Generated {output_path} with {len(paths)} sections')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
