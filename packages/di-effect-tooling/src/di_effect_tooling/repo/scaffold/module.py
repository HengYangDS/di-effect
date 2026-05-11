"""Module scaffold CLI.

Responsibility: create governed Python module skeletons from the module-layout policy.
Usage: invoke through ``di-effect repo scaffold module <path>``.
Boundary: scaffold request binding and file writes only; skeleton rendering stays in module-layout.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.module_layout.normalization.control import load_module_layout_schema
from di_effect_tooling.repo.module_layout.scaffold.skeleton import SUPPORTED_MODULE_SCAFFOLD_KINDS
from di_effect_tooling.repo.module_layout.scaffold.skeleton import render_module_scaffold
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_path
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.scaffold.writing import ScaffoldTarget
from di_effect_tooling.repo.scaffold.writing import write_scaffold_targets

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scaffold a governed Python module.', add_completion=False)

PATH_ARGUMENT = typer.Argument(..., help='Repo-relative Python module path to create.')

KIND_OPTION = typer.Option(
    'library',
    '--kind',
    help='Scaffold kind: {}.'.format(', '.join(SUPPORTED_MODULE_SCAFFOLD_KINDS)),
)

PUBLIC_SYMBOL_OPTION = typer.Option(
    [],
    '--public-symbol',
    help='Public placeholder callable to include; may be passed multiple times.',
)

OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Replace an existing file.')

CHECK_OPTION = check_option(help_text='Verify target content without writing.')


@app.command()
def run(
    ctx: typer.Context,
    path: Path = PATH_ARGUMENT,
    kind: str = KIND_OPTION,
    public_symbol: List[str] = PUBLIC_SYMBOL_OPTION,
    overwrite: bool = OVERWRITE_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Scaffold one governed Python module."""
    return run_local_prepared_command(locals(), runner=_run_scaffold_module)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_scaffold_module(args: object) -> int:
    root = repo_root()
    runtime_args = require_runtime_namespace(args)
    try:
        target = _resolve_target(root, namespace_path(runtime_args, 'path'))
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    schema = load_module_layout_schema(root=root)
    content = render_module_scaffold(
        target,
        schema=schema,
        kind=namespace_str(runtime_args, 'kind', 'library'),
        public_symbols=tuple(namespace_str_list(runtime_args, 'public_symbol')),
    )
    if namespace_bool(runtime_args, 'check'):
        return _check_target(target, content, root=root)
    return write_scaffold_targets(
        (ScaffoldTarget(path=target, content=content),),
        root=root,
        overwrite=namespace_bool(runtime_args, 'overwrite'),
        emit=emit_line,
    )


def _resolve_target(root: Path, path: Path) -> Path:
    raw = Path(path)
    if raw.is_absolute():
        raise ValueError('Module scaffold path must be repo-relative.')
    target = (root / raw).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError('Module scaffold path must stay inside the repository.') from exc
    if target.suffix != '.py':
        raise ValueError('Module scaffold target must be a .py file.')
    return target


def _check_target(target: Path, content: str, *, root: Path) -> int:
    if not target.exists():
        emit_line(f'Missing scaffold: {target.relative_to(root).as_posix()}')
        return 1
    current = read_text(target, encoding='utf-8')
    if current != content:
        emit_line(f'Scaffold drift: {target.relative_to(root).as_posix()}')
        return 1
    emit_line(f'Scaffold up to date: {target.relative_to(root).as_posix()}')
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
