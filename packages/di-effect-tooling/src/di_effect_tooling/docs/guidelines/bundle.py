"""Generate a bundled guidelines markdown file from rules/guidelines."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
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
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.policy.checks.governance.agent_guide import (
    load_agent_guide_contract_policy,
)

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT = repo_root()
DEFAULT_OUTPUT_PATH = REPO_ROOT / DOCS_ARTIFACTS.guidelines_full_markdown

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
    output_path: str | None = OUTPUT_PATH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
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


def _validate_sources(paths: Sequence[Path]) -> int | None:
    missing = [path for path in paths if not path.exists()]
    if not missing:
        return None
    for path in missing:
        emit_line(f'Missing guidelines source: {path}')
    return 1


def _bundle_source_paths() -> tuple[Path, ...]:
    policy = load_agent_guide_contract_policy()
    return tuple(REPO_ROOT / Path(rel_path) for rel_path in policy.GUIDELINE_BUNDLE_SOURCE_PATHS)


def _shift_headings(text: str, shift: int = 1) -> str:
    lines: list[str] = []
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


def _run(args: object) -> int:
    runtime_args = require_runtime_namespace(args)
    paths = _bundle_source_paths()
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
