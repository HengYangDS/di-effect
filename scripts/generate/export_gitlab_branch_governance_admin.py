"""Export the tracked GitLab branch-governance admin surface locally.

Responsibility: Render local GitLab branch-governance exports from the tracked contract.
Usage: Emit Markdown or JSON to stdout or to one explicit output file.
Boundary: Read tracked policy state and write one optional local artifact only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.gitlab_branch_governance_policy import (
    build_gitlab_admin_baseline_payload,
)
from di_effect_tooling.repo.gitlab_branch_governance_policy import (
    render_gitlab_admin_checklist_markdown,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_SUPPORTED_FORMATS = ('markdown', 'json')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Export the tracked GitLab branch-governance admin surface.',
    add_completion=False,
)

FORMAT_OPTION = typer.Option(
    'markdown',
    '--format',
    help='Export format: markdown or json.',
)
OUTPUT_OPTION = typer.Option(
    None,
    '--output',
    help='Optional output file path. Defaults to stdout when omitted.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check whether the target output file already matches the rendered export.',
)


@app.command()
def run(
    ctx: typer.Context,
    format_name: str = FORMAT_OPTION,
    output: Optional[Path] = OUTPUT_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Export the GitLab admin surface."""
    args = prepare_cli_args(
        ctx,
        format_name=format_name,
        output=output,
        check=check,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _json_value(value):
    """Return one JSON-serializable value with tuples normalized."""
    if isinstance(value, dict):
        return {str(key): _json_value(value[key]) for key in sorted(value)}
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    return value


def _normalize_format(value: str) -> str:
    """Return one normalized export format token."""
    token = value.strip().lower()
    if token not in _SUPPORTED_FORMATS:
        message = 'unsupported format {0!r}; expected one of: {1}'.format(
            value,
            ', '.join(_SUPPORTED_FORMATS),
        )
        raise ValueError(message)
    return token


def _render_export(format_name: str) -> str:
    """Render the selected export format."""
    token = _normalize_format(format_name)
    if token == 'markdown':
        return render_gitlab_admin_checklist_markdown().rstrip('\n') + '\n'
    payload = _json_value(build_gitlab_admin_baseline_payload())
    return dump_json_document(payload, indent=2, sort_keys=True) + '\n'


def _resolve_output_path(root: Path, output: Optional[Path]) -> Optional[Path]:
    """Resolve one optional output path relative to repo root."""
    if output is None:
        return None
    if output.is_absolute():
        return output
    return (root / output).resolve()


def _run(args: SimpleNamespace) -> int:
    """Execute the export workflow."""
    root = repo_root()
    output_path = _resolve_output_path(root, getattr(args, 'output', None))
    try:
        rendered = _render_export(str(args.format_name))
    except ValueError as exc:
        emit_line('ERROR: {0}'.format(str(exc)), file=sys.stderr)
        return 2

    if getattr(args, 'check', False):
        if output_path is None:
            emit_line('ERROR: --check requires --output', file=sys.stderr)
            return 2
        existing = ''
        if output_path.exists():
            existing = read_text(output_path, encoding='utf-8')
        if existing == rendered:
            emit_line('{0} is up to date.'.format(output_path))
            return 0
        emit_line('{0} is out of date.'.format(output_path), file=sys.stderr)
        return 1

    if output_path is None:
        sys.stdout.write(rendered)
        return 0

    write_text(output_path, rendered, encoding='utf-8', newline='\n', ensure_parent=True)
    emit_line('Wrote {0}'.format(output_path))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
