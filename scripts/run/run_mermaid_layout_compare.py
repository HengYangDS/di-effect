"""Render Mermaid diagrams with two layout renderers for visual comparison."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_LAYOUT_COMPARE_DIR
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    root='examples',
    base_config='.config/lint/markdown/mermaid.json',
    output_root=DOCS_MERMAID_LAYOUT_COMPARE_DIR,
    renderer_a='dagre',
    renderer_b='elk',
    jobs=None,
    cache=None,
    forbid_legacy_neutral_theme=True,
    strip_default_renderer=True,
)

_VALID_RENDERERS = {'dagre', 'elk'}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to --root).',
)

app = typer.Typer(help='Render Mermaid diagrams with two layout renderers.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        _DEFAULTS.root,
        '--root',
        help='Root directory to scan for Markdown files.',
    ),
    base_config: str = typer.Option(
        _DEFAULTS.base_config,
        '--base-config',
        help='Base Mermaid config JSON path.',
    ),
    output_root: str = typer.Option(
        _DEFAULTS.output_root,
        '--output-root',
        help='Output directory for renderer comparison artifacts.',
    ),
    renderer_a: str = typer.Option(
        _DEFAULTS.renderer_a,
        '--renderer-a',
        help='First flowchart renderer (dagre or elk).',
    ),
    renderer_b: str = typer.Option(
        _DEFAULTS.renderer_b,
        '--renderer-b',
        help='Second flowchart renderer (dagre or elk).',
    ),
    jobs: Optional[int] = typer.Option(
        _DEFAULTS.jobs,
        '--jobs',
        '-j',
        help='Override Mermaid render parallelism.',
    ),
    cache: Optional[bool] = typer.Option(
        _DEFAULTS.cache,
        '--cache/--no-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    forbid_legacy_neutral_theme: bool = typer.Option(
        _DEFAULTS.forbid_legacy_neutral_theme,
        '--forbid-legacy-neutral-theme/--allow-legacy-neutral-theme',
        help='Fail when Mermaid blocks use inline legacy theme "neutral".',
    ),
    strip_default_renderer: bool = typer.Option(
        _DEFAULTS.strip_default_renderer,
        '--strip-default-renderer/--keep-default-renderer',
        help='Strip inline flowchart.defaultRenderer during A/B rendering.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run Mermaid layout comparison using two renderer configs."""
    args = SimpleNamespace(
        root=root,
        base_config=base_config,
        output_root=output_root,
        renderer_a=renderer_a,
        renderer_b=renderer_b,
        jobs=jobs,
        cache=cache,
        forbid_legacy_neutral_theme=forbid_legacy_neutral_theme,
        strip_default_renderer=strip_default_renderer,
        paths=paths,
    )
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


def _run(args: SimpleNamespace) -> int:
    """Execute layout comparison flow."""
    if args.renderer_a not in _VALID_RENDERERS:
        raise typer.BadParameter('renderer-a must be dagre or elk.')
    if args.renderer_b not in _VALID_RENDERERS:
        raise typer.BadParameter('renderer-b must be dagre or elk.')
    if args.renderer_a == args.renderer_b:
        raise typer.BadParameter('renderer-a and renderer-b must be different.')

    root = repo_root()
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
        forbid_legacy_neutral_theme=args.forbid_legacy_neutral_theme,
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
        forbid_legacy_neutral_theme=args.forbid_legacy_neutral_theme,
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

    emit_line('Layout comparison artifacts written to: {0}'.format(output_root_path))
    emit_line('Renderer {0}: {1}'.format(args.renderer_a, output_root_path / args.renderer_a))
    emit_line('Renderer {0}: {1}'.format(args.renderer_b, output_root_path / args.renderer_b))
    return 0


def _build_render_command(
    *,
    root_path: Path,
    output_dir: Path,
    config_path: Path,
    jobs: Optional[int],
    cache: Optional[bool],
    forbid_legacy_neutral_theme: bool,
    strip_default_renderer: bool,
    paths: List[Path],
) -> List[str]:
    """Build Mermaid render command for one renderer."""
    command = build_module_command(
        'scripts.checks.check_mermaid_render',
        '--root',
        str(root_path),
        '--output-dir',
        str(output_dir),
        '--mermaid-config',
        str(config_path),
    )
    if jobs is not None:
        command.extend(['--jobs', str(jobs)])
    if cache is not None:
        command.append('--cache' if cache else '--no-cache')
    if forbid_legacy_neutral_theme:
        command.append('--forbid-legacy-neutral-theme')
    if strip_default_renderer:
        command.append('--strip-default-renderer')
    if paths:
        command.extend([str(path) for path in paths])
    return command


def _load_json(path: Path) -> Dict[str, Any]:
    """Load JSON object from file."""
    if not path.is_file():
        raise typer.BadParameter(f'Base config not found: {path}')
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f'Invalid JSON config {path}: {exc}') from exc
    if not isinstance(payload, dict):
        raise typer.BadParameter(f'Base config must be a JSON object: {path}')
    return payload


def _write_renderer_config(base_payload: Dict[str, Any], renderer: str, path: Path) -> None:
    """Write a renderer-specific Mermaid config file."""
    payload = json.loads(json.dumps(base_payload))
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        flowchart = {}
        payload['flowchart'] = flowchart
    flowchart['defaultRenderer'] = renderer
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def _should_clean_output(cache: Optional[bool]) -> bool:
    """Return whether renderer output directories should be cleaned."""
    return cache is False


def _prepare_renderer_output(path: Path, *, clean: bool = True) -> None:
    """Prepare renderer output directory, preserving cache when requested."""
    if clean:
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
