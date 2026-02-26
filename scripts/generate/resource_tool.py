"""Resource pack helper tooling."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.paths import DDB_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT
from di_effect_stdlib.resources.paths import SQL_RESOURCE_TYPE
from di_effect_stdlib.resources.paths import build_ddb_relpath
from di_effect_stdlib.resources.paths import build_generic_relpath
from di_effect_stdlib.resources.paths import build_sql_relpath
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts.generate import generate_resource_registry as registry_tool

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

MANIFEST_TOML = 'manifest.toml'
MANIFEST_JSON = 'manifest.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Resource pack helper tooling.', add_completion=False)


@app.command()
def lock(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=False,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command()
def check(
    ctx: typer.Context,
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
        check=True,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return registry_tool._run(args)


@app.command()
def add(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    name: str = typer.Option(..., '--name', help='Resource base name without extension.'),
    resource_type: str = typer.Option(
        SQL_RESOURCE_TYPE,
        '--type',
        help='Resource type (sql/ddb/other).',
    ),
    pack: str = typer.Option('examples', '--pack', help='Target resource pack name.'),
    scope: str = typer.Option('examples', '--scope', help='Scope segment.'),
    domain: List[str] = typer.Option(  # noqa: B008
        None,
        '--domain',
        help='Domain segment (repeat for multiple).',
    ),
    dialect: Optional[str] = typer.Option(None, '--dialect', help='SQL dialect segment.'),
    version: str = typer.Option('v1', '--version', help='Resource version (v1, v2, ...).'),
    filename: Optional[str] = typer.Option(
        None,
        '--filename',
        help='Explicit filename for non-sql/ddb resource types.',
    ),
    content: Optional[str] = typer.Option(
        None,
        '--content',
        help='File content to write (defaults to a minimal stub).',
    ),
    overwrite: bool = typer.Option(False, '--overwrite', help='Overwrite existing file.'),
    no_lock: bool = typer.Option(False, '--no-lock', help='Skip registry/lock refresh.'),
    packs_root: str = typer.Option(
        str(registry_tool.DEFAULT_PACKS_ROOT),
        '--packs-root',
        help='Root directory containing resource packs.',
    ),
    registry: str = typer.Option(
        str(registry_tool.DEFAULT_REGISTRY_PATH),
        '--registry',
        help='Output registry JSON path.',
    ),
    lock_path: str = typer.Option(
        str(registry_tool.DEFAULT_LOCK_PATH),
        '--lock',
        help='Output lock JSON path.',
    ),
    release: str = typer.Option(
        registry_tool.DEFAULT_RELEASE,
        '--release',
        help='Release name for the lock payload.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        name=name,
        resource_type=resource_type,
        pack=pack,
        scope=scope,
        domain=domain or [],
        dialect=dialect,
        version=version,
        filename=filename,
        content=content,
        overwrite=overwrite,
        no_lock=no_lock,
        packs_root=packs_root,
        registry=registry,
        lock=lock_path,
        release=release,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_add(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_path(root: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate
    return (root / candidate).resolve()


def _load_manifest(pack_dir: Path) -> dict:
    toml_path = pack_dir / MANIFEST_TOML
    if toml_path.exists():
        return load_toml_file(str(toml_path))
    json_path = pack_dir / MANIFEST_JSON
    if json_path.exists():
        return load_json_file(str(json_path))
    raise FileNotFoundError(f'manifest not found in {pack_dir}')


def _apply_version_to_filename(filename: str, version: str) -> str:
    if not version or version == 'v1':
        return filename
    if '@' in filename:
        raise ValueError('filename already contains a version suffix')
    stem, ext = os.path.splitext(filename)
    if ext:
        return f'{stem}@{version}{ext}'
    return f'{filename}@{version}'


def _resolve_stub(resource_type: str, content: Optional[str]) -> str:
    if content is not None:
        return content
    if resource_type == SQL_RESOURCE_TYPE:
        return '-- TODO\n'
    if resource_type == DDB_RESOURCE_TYPE:
        return '// TODO\n'
    return ''


def _build_relpath(args: SimpleNamespace, scripts_root: str) -> str:
    resource_type = args.resource_type.lower()
    if resource_type == SQL_RESOURCE_TYPE:
        dialect = args.dialect or DEFAULT_SQL_DIALECT
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_sql_relpath(
            name=name,
            dialect=dialect,
            scope=args.scope,
            domain=args.domain,
            include_scripts_root=True,
        )
    elif resource_type == DDB_RESOURCE_TYPE:
        name = _apply_version_to_filename(args.name, args.version)
        relpath = build_ddb_relpath(
            name=name,
            scope=args.scope,
            domain=args.domain,
            include_scripts_root=True,
        )
    else:
        if not args.filename:
            raise ValueError('filename is required for non-sql/ddb resources')
        name = _apply_version_to_filename(args.filename, args.version)
        relpath = build_generic_relpath(
            resource_type=resource_type,
            name=name,
            scope=args.scope,
            domain=args.domain,
            include_scripts_root=True,
        )
    if not relpath.startswith(f'{scripts_root}/'):
        relpath = f'{scripts_root}/{relpath}'
    return relpath


def _run_add(args: SimpleNamespace) -> int:
    root = repo_root()
    packs_root = _resolve_path(root, args.packs_root)
    pack_dir = packs_root / args.pack
    if not pack_dir.exists():
        emit_line(f'Pack not found: {pack_dir}')
        return 1
    manifest = _load_manifest(pack_dir)
    scripts_root = str(manifest.get('scripts_root') or 'scripts').strip() or 'scripts'
    try:
        relpath = _build_relpath(args, scripts_root)
    except ValueError as exc:
        emit_line(f'ERROR: {exc}')
        return 1
    target = pack_dir / relpath
    if target.exists() and not args.overwrite:
        emit_line(f'File already exists: {target}')
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    stub = _resolve_stub(args.resource_type.lower(), args.content)
    write_text(target, stub, encoding='utf-8', newline='\n')
    emit_line(f'Wrote resource: {target}')

    if args.no_lock:
        return 0

    lock_args = SimpleNamespace(
        packs_root=args.packs_root,
        registry=args.registry,
        lock=args.lock,
        release=args.release,
        check=False,
    )
    return registry_tool._run(lock_args)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
