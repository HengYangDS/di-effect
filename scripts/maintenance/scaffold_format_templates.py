"""Scaffold format templates for repo configs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import format_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = SCRIPT_ROOT

DEFAULT_OUTPUT_DIR = ROOT / 'var' / 'templates' / 'format'
YAML_ALLOWED_PREFIXES = ('.config/', '.github/', 'rules/', 'tools/', 'var/')
JSON_ALLOWED_PREFIXES = ('var/',)

TOML_TEMPLATE = """# TOML config template
# Human-authored config with stable diffs.
schema_version = 1
name = "example"

[owner]
team = "platform"
contact = "team@example.com"

[settings]
enabled = true
retry_count = 3
"""

YAML_TEMPLATE = """# YAML tool config template (tool-bound)
# Keep YAML under tool-driven prefixes.
schema_version: 1
name: "example"

owner:
  team: "platform"
  contact: "team@example.com"

settings:
  enabled: true
  retry_count: 3
"""
JSON_TEMPLATE = """{
  "$schema": "https://example.invalid/schema.json",
  "schema_version": 1,
  "name": "example",
  "owner": {
    "team": "platform",
    "contact": "team@example.com"
  },
  "settings": {
    "enabled": true,
    "retry_count": 3
  }
}
"""

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scaffold format templates for TOML/YAML/JSON.', add_completion=False)

_OUTPUT_DIR_OPTION = typer.Option(
    str(DEFAULT_OUTPUT_DIR),
    '--output-dir',
    help='Output directory for template files.',
)

_INCLUDE_YAML_OPTION = typer.Option(
    True,
    '--include-yaml/--skip-yaml',
    help='Include tool-bound YAML template.',
)

_INCLUDE_JSON_OPTION = typer.Option(
    False,
    '--include-json',
    help='Include JSON template (machine output).',
)

_OVERWRITE_OPTION = typer.Option(
    False,
    '--overwrite',
    help='Overwrite existing template files.',
)


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = _OUTPUT_DIR_OPTION,
    include_yaml: bool = _INCLUDE_YAML_OPTION,
    include_json: bool = _INCLUDE_JSON_OPTION,
    overwrite: bool = _OVERWRITE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Scaffold format templates under the requested directory.

    Args:
        ctx: Typer context.
        output_dir: Output directory for template files.
        include_yaml: Whether to include the YAML template.
        include_json: Whether to include the JSON template.
        overwrite: Whether to overwrite existing templates.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.

    Returns:
        Process exit code, where 0 is success.
    """
    args = SimpleNamespace(
        output_dir=output_dir,
        include_yaml=include_yaml,
        include_json=include_json,
        overwrite=overwrite,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    output_path = _resolve_output_dir(args.output_dir)
    _validate_output_dir(
        output_path,
        include_yaml=args.include_yaml,
        include_json=args.include_json,
    )
    return _scaffold(
        output_path,
        include_yaml=args.include_yaml,
        include_json=args.include_json,
        overwrite=args.overwrite,
    )


# ============================================================================
# Helpers
# ============================================================================


def _resolve_output_dir(output_dir: str) -> Path:
    """Resolve the output directory to an absolute path.

    Args:
        output_dir: Raw output directory path.

    Returns:
        Absolute output directory path.
    """
    path = Path(output_dir)
    if not path.is_absolute():
        path = ROOT / path
    return path


def _is_prefix_allowed(rel: str, prefixes: Tuple[str, ...]) -> bool:
    """Return True when the relative path matches an allowed prefix.

    Args:
        rel: Relative path to check.
        prefixes: Allowed prefix list.

    Returns:
        True when the path matches an allowed prefix.
    """
    for prefix in prefixes:
        prefix_clean = prefix.rstrip('/')
        if rel == prefix_clean or rel.startswith(prefix):
            return True
    return False


def _validate_output_dir(output_dir: Path, *, include_yaml: bool, include_json: bool) -> None:
    """Validate that the output directory is within allowed prefixes.

    Args:
        output_dir: Target directory for scaffolding.
        include_yaml: Whether YAML templates are enabled.
        include_json: Whether JSON templates are enabled.

    Raises:
        typer.BadParameter: When the output directory is invalid.
    """
    try:
        rel = output_dir.relative_to(ROOT).as_posix()
    except ValueError as exc:
        raise typer.BadParameter('Output dir must be inside the repo root.') from exc
    if include_yaml and not _is_prefix_allowed(rel, YAML_ALLOWED_PREFIXES):
        allowed = ', '.join(YAML_ALLOWED_PREFIXES)
        message = f'YAML templates must live under tool-bound prefixes: {allowed}'
        raise typer.BadParameter(message)
    if include_json and not _is_prefix_allowed(rel, JSON_ALLOWED_PREFIXES):
        raise typer.BadParameter('JSON templates must be generated under var/.')


def _build_targets(
    output_dir: Path, *, include_yaml: bool, include_json: bool
) -> List[Tuple[Path, str]]:
    """Build the list of template targets to scaffold.

    Args:
        output_dir: Output directory for templates.
        include_yaml: Whether YAML templates are enabled.
        include_json: Whether JSON templates are enabled.

    Returns:
        List of template file paths and their contents.
    """
    targets: List[Tuple[Path, str]] = [(output_dir / 'config.template.toml', TOML_TEMPLATE)]
    if include_yaml:
        targets.append((output_dir / 'config.template.yaml', YAML_TEMPLATE))
    if include_json:
        targets.append((output_dir / 'config.template.json', JSON_TEMPLATE))
    return targets


def _ensure_newline(content: str) -> str:
    """Ensure content ends with a newline."""
    if content.endswith('\n'):
        return content
    return content + '\n'


def _write_file(path: Path, content: str) -> None:
    """Write a template file and emit a log line.

    Args:
        path: Output file path.
        content: Template content.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, _ensure_newline(content), encoding='utf-8', newline='\n')
    emit_line('Wrote: {0}'.format(format_path(path, ROOT)))


def _scaffold(output_dir: Path, *, include_yaml: bool, include_json: bool, overwrite: bool) -> int:
    """Create template files in the output directory.

    Args:
        output_dir: Output directory for templates.
        include_yaml: Whether YAML templates are enabled.
        include_json: Whether JSON templates are enabled.
        overwrite: Whether to overwrite existing files.

    Returns:
        Process exit code, where 0 is success.
    """
    targets = _build_targets(output_dir, include_yaml=include_yaml, include_json=include_json)
    existing = [path for path, _ in targets if path.exists()]
    if existing and not overwrite:
        emit_line('Scaffold already exists. Use --overwrite to replace:')
        for path in existing:
            emit_line('  {0}'.format(format_path(path, ROOT)))
        return 1
    output_dir.mkdir(parents=True, exist_ok=True)
    for path, content in targets:
        _write_file(path, content)
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
