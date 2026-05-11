"""Documentation placeholder-token scan CLI."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths

# ============================================================================
# Types and Constants
# ============================================================================

PLACEHOLDER_TOKENS = ('TODO', 'TBD', 'XXX', 'FIXME')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scan docs for placeholder tokens.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Markdown files or directories to scan.')

ALLOW_PATH_OPTION = typer.Option(None, '--allow-path')


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs', '--root'),
    paths: List[Path] = PATHS_ARGUMENT,
    allow_paths: Optional[List[Path]] = ALLOW_PATH_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command workflow."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    pattern = re.compile(r'\b({})\b'.format('|'.join(PLACEHOLDER_TOKENS)))
    findings = []
    for path in selected_markdown_paths(
        getattr(args, 'paths', None), default_root=Path(str(getattr(args, 'root', 'docs')))
    ):
        for line_no, line in enumerate(read_lines(path, encoding='utf-8'), start=1):
            match = pattern.search(line)
            if match:
                findings.append(f'{path}:{line_no}: {match.group(0)} {line.strip()}')
    return emit_findings(
        'Placeholder scan', findings, hint='replace placeholders or move them to allowed templates'
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
