"""Mermaid layout-comparison CLI and runtime.

Responsibility: expose the canonical Mermaid layout-compare CLI surface, prepare
renderer-specific configs, execute paired Mermaid renders, and report artifact roots.
Usage: invoke via `di-effect docs mermaid layout-compare`.
Boundary: repository-local file preparation, CLI binding, plus subprocess dispatch.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from copy import deepcopy
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.io.paths import normalize_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.context_types import CallbackContext
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.mermaid.command_signatures import build_layout_compare_command_signature
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

from .commands import build_mermaid_check_command

# ============================================================================
# Types and Constants
# ============================================================================

_VALID_RENDERERS = frozenset({'dagre', 'elk'})
_DEFAULTS = RuntimeNamespace(
    root='examples',
    base_config='.config/lint/markdown/mermaid.json',
    output_root=DOCS_ARTIFACTS.mermaid_layout_compare_dir,
    renderer_a='dagre',
    renderer_b='elk',
    jobs=None,
    cache=None,
    forbid_inline_neutral_theme=True,
    strip_default_renderer=True,
)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to --root).',
)

# ============================================================================
# Public API
# ============================================================================


def run_command(ctx: CallbackContext = None, **command_locals: object) -> int:
    """Run Mermaid layout comparison using two renderer configs."""
    resolved_locals = dict(command_locals)
    if ctx is not None:
        if 'ctx' in resolved_locals:
            raise TypeError('ctx provided twice')
        resolved_locals['ctx'] = ctx
    return run_local_prepared_command(
        resolved_locals,
        runner=run_mermaid_layout_compare,
        runner_kwargs={'root': repo_root(), 'emit': emit_line},
    )


def build_app() -> object:
    """Build the Typer application for Mermaid layout comparison."""
    app = typer.Typer(
        help='Render Mermaid diagrams with two layout renderers.',
        add_completion=False,
    )
    cast(Any, run_command).__signature__ = build_layout_compare_command_signature(
        _DEFAULTS,
        paths_argument=PATHS_ARGUMENT,
        config_option=CONFIG_OPTION,
        config_section_option=CONFIG_SECTION_OPTION,
        log_json_option=LOG_JSON_OPTION,
    )
    app.command('run')(run_command)
    return app


def run_mermaid_layout_compare(
    args: RuntimeNamespace,
    *,
    root: Path,
    emit: Callable[[str], None],
) -> int:
    """Execute paired Mermaid renders for layout comparison."""
    _validate_renderers(args.renderer_a, args.renderer_b)

    root_path = normalize_path(Path(args.root), root)
    base_config_path = normalize_path(Path(args.base_config), root)
    output_root_path = normalize_path(Path(args.output_root), root)
    output_root_path.mkdir(parents=True, exist_ok=True)

    base_payload = _load_json(base_config_path)
    config_dir = output_root_path / 'configs'
    config_dir.mkdir(parents=True, exist_ok=True)

    config_a = config_dir / f'mermaid.{args.renderer_a}.json'
    config_b = config_dir / f'mermaid.{args.renderer_b}.json'
    _write_renderer_config(base_payload, args.renderer_a, config_a)
    _write_renderer_config(base_payload, args.renderer_b, config_b)

    output_a_dir = output_root_path / args.renderer_a
    output_b_dir = output_root_path / args.renderer_b
    clean_outputs = _should_clean_output(args.cache)
    _prepare_renderer_output(output_a_dir, clean=clean_outputs)
    _prepare_renderer_output(output_b_dir, clean=clean_outputs)

    command_a = _build_render_command(
        root_path=root_path,
        output_dir=output_a_dir,
        config_path=config_a,
        jobs=args.jobs,
        cache=args.cache,
        forbid_inline_neutral_theme=args.forbid_inline_neutral_theme,
        strip_default_renderer=args.strip_default_renderer,
        paths=args.paths,
    )
    code_a = run_labeled_command(
        f'Compare Mermaid layout ({args.renderer_a})',
        command_a,
        cwd=root,
    )
    if code_a != 0:
        return code_a

    command_b = _build_render_command(
        root_path=root_path,
        output_dir=output_b_dir,
        config_path=config_b,
        jobs=args.jobs,
        cache=args.cache,
        forbid_inline_neutral_theme=args.forbid_inline_neutral_theme,
        strip_default_renderer=args.strip_default_renderer,
        paths=args.paths,
    )
    code_b = run_labeled_command(
        f'Compare Mermaid layout ({args.renderer_b})',
        command_b,
        cwd=root,
    )
    if code_b != 0:
        return code_b

    emit(f'Layout comparison artifacts written to: {output_root_path}')
    emit(f'Renderer {args.renderer_a}: {output_a_dir}')
    emit(f'Renderer {args.renderer_b}: {output_b_dir}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_renderers(renderer_a: str, renderer_b: str) -> None:
    if renderer_a not in _VALID_RENDERERS:
        raise typer.BadParameter('renderer-a must be dagre or elk.')
    if renderer_b not in _VALID_RENDERERS:
        raise typer.BadParameter('renderer-b must be dagre or elk.')
    if renderer_a == renderer_b:
        raise typer.BadParameter('renderer-a and renderer-b must be different.')


def _build_render_command(
    *,
    root_path: Path,
    output_dir: Path,
    config_path: Path,
    jobs: Optional[int],
    cache: Optional[bool],
    forbid_inline_neutral_theme: bool,
    strip_default_renderer: bool,
    paths: List[Path],
) -> List[str]:
    return build_mermaid_check_command(
        root=root_path,
        output_dir=output_dir,
        mermaid_config=config_path,
        jobs=jobs,
        cache=cache,
        forbid_inline_neutral_theme=forbid_inline_neutral_theme,
        strip_default_renderer=strip_default_renderer,
        paths=paths,
    )


def _load_json(path: Path) -> Dict[str, object]:
    if not path.is_file():
        raise typer.BadParameter(f'Base config not found: {path}')
    try:
        return load_json_mapping(path)
    except TypeError as exc:
        raise typer.BadParameter(f'Base config must be a JSON object: {path}') from exc
    except (UnicodeDecodeError, ValueError) as exc:
        raise typer.BadParameter(f'Invalid JSON config {path}: {exc}') from exc


def _write_renderer_config(base_payload: Dict[str, object], renderer: str, path: Path) -> None:
    payload = deepcopy(base_payload)
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        flowchart = {}
        payload['flowchart'] = flowchart
    flowchart_mapping = cast(Dict[str, object], flowchart)
    flowchart_mapping['defaultRenderer'] = renderer
    write_json_mapping(path, payload, ensure_parent=True, sort_keys=True)


def _should_clean_output(cache: Optional[bool]) -> bool:
    return cache is False


def _prepare_renderer_output(path: Path, *, clean: bool = True) -> None:
    if clean:
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


# ============================================================================
# Module State
# ============================================================================

app = build_app()

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
