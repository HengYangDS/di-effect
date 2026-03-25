"""Check that every registry entry has required schema fields.

Required fields: knowledge_class, authority, render, portal.
Exits non-zero when any entry is missing a required field.

Usage:
    python -m scripts.checks.check_doc_registry_completeness
    python -m scripts.checks.check_doc_registry_completeness --registry docs/_meta/registry.toml
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_REQUIRED_FIELDS = ('knowledge_class', 'authority', 'render', 'portal')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that every registry entry has required schema fields.', add_completion=False
)

REGISTRY_OPTION = typer.Option(
    _DEFAULT_REGISTRY.as_posix(),
    '--registry',
    help='Path to registry.toml',
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = REGISTRY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the registry completeness check."""
    args = SimpleNamespace(registry=registry)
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
# Public API
# ============================================================================


def _check_registry_completeness(
    registry_path: Path = _DEFAULT_REGISTRY,
) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    text = registry_path.read_text('utf-8')
    data = tomllib.loads(text)
    docs = data.get('documents')
    if not isinstance(docs, list):
        docs = data.get('entries', [])

    violations: List[str] = []
    for i, entry in enumerate(docs):
        if not isinstance(entry, dict):
            continue
        path = entry.get('path', f'<entry-{i}>')
        missing = [f for f in _REQUIRED_FIELDS if f not in entry]
        if missing:
            violations.append(f'{path}: missing fields {missing}')
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the registry completeness check."""
    violations = _check_registry_completeness(Path(args.registry))
    if violations:
        emit_line(f'Registry completeness: {len(violations)} violations')
        for violation in violations[:20]:
            emit_line(f'  {violation}')
        if len(violations) > 20:
            emit_line(f'  ... and {len(violations) - 20} more')
        return 1

    emit_line('Registry completeness: all entries have required fields.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
