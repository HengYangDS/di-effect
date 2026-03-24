"""Validate machine documents against their JSON Schemas.

Matches registry machine-doc entries to schemas by type and path pattern,
then validates the parsed content.

Usage::

    python -m scripts.checks.check_machine_doc_schema
    python -m scripts.checks.check_machine_doc_schema --registry docs/_meta/registry.toml
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import jsonschema
import yaml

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
_SCHEMA_DIR = Path('resources/schema/docos')

# Mapping: (type-prefix, path-glob-hint) -> schema filename
_SCHEMA_MAP: List[Tuple[str, str, str]] = [
    ('machine-config', 'skills/', 'skill-agent-yaml.schema.json'),
    ('machine-policy', '.config/tooling/', 'policy-toml.schema.json'),
]

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate machine documents against their JSON Schemas.', add_completion=False
)

REGISTRY_OPTION = typer.Option(
    _DEFAULT_REGISTRY.as_posix(),
    '--registry',
    help='Path to registry.toml',
)

SCHEMA_DIR_OPTION = typer.Option(
    _SCHEMA_DIR.as_posix(),
    '--schema-dir',
    help='Path to schema directory',
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = REGISTRY_OPTION,
    schema_dir: str = SCHEMA_DIR_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the machine document schema validation."""
    args = SimpleNamespace(registry=registry, schema_dir=schema_dir)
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


def _check_machine_doc_schemas(
    root: Path = Path('.'),
    registry_path: Path = _DEFAULT_REGISTRY,
    schema_dir: Path = _SCHEMA_DIR,
) -> List[str]:
    """Return list of validation violation messages (empty == pass)."""
    reg_file = root / registry_path
    text = reg_file.read_text('utf-8')
    data = tomllib.loads(text)
    docs = data.get('documents')
    if not isinstance(docs, list):
        docs = data.get('entries', [])

    violations: List[str] = []
    checked = 0
    for entry in docs:
        if not isinstance(entry, dict):
            continue
        etype = entry.get('type', '')
        if not etype.startswith('machine'):
            continue
        epath = entry.get('path', '')
        schema = _find_schema(etype, epath, root / schema_dir)
        if schema is None:
            continue
        full = root / epath
        if not full.is_file():
            violations.append(f'{epath}: file not found')
            continue
        try:
            doc_data = _load_doc(full)
        except Exception as exc:
            violations.append(f'{epath}: parse error: {exc}')
            continue
        if doc_data is None:
            continue
        try:
            jsonschema.validate(doc_data, schema)
            checked += 1
        except jsonschema.ValidationError as ve:
            violations.append(f'{epath}: {ve.message}')

    if not violations:
        emit_line(f'Machine doc schema check: {checked} docs validated, all passed.')
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _load_doc(path: Path) -> Optional[Dict[str, Any]]:
    """Load a YAML or TOML file into a dict."""
    suffix = path.suffix
    text = path.read_text('utf-8')
    if suffix in ('.yaml', '.yml'):
        return yaml.safe_load(text)
    if suffix == '.toml':
        return tomllib.loads(text)
    if suffix == '.json':
        return json.loads(text)
    return None


def _find_schema(
    entry_type: str,
    entry_path: str,
    schema_dir: Path,
) -> Optional[Dict[str, Any]]:
    """Return the parsed JSON Schema for a given machine-doc entry, or None."""
    for type_prefix, path_hint, schema_file in _SCHEMA_MAP:
        if entry_type.startswith(type_prefix) and path_hint in entry_path:
            sf = schema_dir / schema_file
            if sf.is_file():
                return json.loads(sf.read_text('utf-8'))
    return None


def _run(args: SimpleNamespace) -> int:
    """Execute the machine document schema validation."""
    violations = _check_machine_doc_schemas(
        root=Path('.'),
        registry_path=Path(args.registry),
        schema_dir=Path(args.schema_dir),
    )
    if violations:
        emit_line(f'Machine doc schema check: {len(violations)} violations')
        for violation in violations[:20]:
            emit_line(f'  {violation}')
        if len(violations) > 20:
            emit_line(f'  ... and {len(violations) - 20} more')
        return 1
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
