"""Agentic diagram-design workflow control surface."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.automation.optimize.agentic.workflow._layout import (
    evaluate_renderer_quality,
)
from di_effect_tooling.docs.automation.optimize.agentic.workflow.candidates import (
    score_mermaid_text,
)
from di_effect_tooling.docs.automation.optimize.agentic.workflow.candidates import select_candidate
from di_effect_tooling.docs.automation.optimize.agentic.workflow.graphviz import (
    build_env_with_graphviz_bin,
)
from di_effect_tooling.docs.automation.optimize.agentic.workflow.graphviz import (
    resolve_graphviz_bin_dir,
)
from di_effect_tooling.docs.automation.optimize.agentic.workflow.mapping import (
    build_artifact_source_index,
)
from di_effect_tooling.docs.automation.optimize.agentic.workflow.mapping import (
    build_replacement_manifest,
)
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import build_docs_tool_command
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_COMPARE_SCOPE = [Path('examples/README.md')]

# ============================================================================
# CLI
# ============================================================================

COMPARE_SCOPE_ARGUMENT = typer.Argument(
    None, help='Markdown files/directories for Mermaid A/B comparison.'
)

app = typer.Typer(
    help='Run diagram design workflow (LikeC4 + Mermaid review).', add_completion=False
)


@app.command(name='run')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    models_dir: str = typer.Option('tools/likec4/models', '--models-dir'),
    candidates_root: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_candidates_dir, '--candidates-root'
    ),
    selected_outdir: str = typer.Option(
        DOCS_ARTIFACTS.mermaid_likec4_best_dir, '--selected-outdir'
    ),
    report_path: str = typer.Option(DOCS_ARTIFACTS.diagram_design_report_json, '--report-path'),
    showcase_path: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_showcase_markdown, '--showcase-path'
    ),
    manifest_path: str = typer.Option(
        DOCS_ARTIFACTS.diagram_design_replacement_manifest_json, '--manifest-path'
    ),
    compare_root: str = typer.Option('examples', '--compare-root'),
    compare_jobs: int | None = typer.Option(None, '--compare-jobs'),
    *,
    compare_cache: bool | None = typer.Option(None, '--compare-cache/--no-compare-cache'),
    use_dot: bool = true_option('--use-dot/--no-use-dot'),
    skip_likec4: bool = false_option('--skip-likec4'),
    skip_compare: bool = true_option('--skip-compare/--no-skip-compare'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    compare_scope: list[Path] = COMPARE_SCOPE_ARGUMENT,
) -> int:
    """Run a practical diagram design workflow."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:  # noqa: C901
    """Execute workflow stages."""
    root = repo_root()
    models_dir = _repo_path(root, args.models_dir)
    candidates_root = _repo_path(root, args.candidates_root)
    selected_outdir = _repo_path(root, args.selected_outdir)
    report_path = _repo_path(root, args.report_path)
    showcase_path = _repo_path(root, args.showcase_path)
    manifest_path = _repo_path(root, args.manifest_path)
    compare_root = _repo_path(root, args.compare_root)
    compare_scope = list(args.compare_scope or _DEFAULT_COMPARE_SCOPE)
    compare_output_root = root / DOCS_ARTIFACTS.mermaid_layout_compare_dir
    report_payload: dict[str, object] | None = None
    renderer_quality: dict[str, object] | None = None
    manifest_payload: dict[str, object] | None = None

    if not args.skip_likec4:
        if not models_dir.is_dir():
            return 1
        candidate_dirs: dict[str, Path] = {}
        wasm_dir = candidates_root / 'likec4-wasm'
        _prepare_dir(wasm_dir)
        code = run_labeled_command(
            'Diagram design stage: LikeC4 (wasm layout)',
            _build_likec4_command(models_dir=models_dir, outdir=wasm_dir, use_dot=False),
            cwd=root,
        )
        if code != 0:
            return code
        if _count_mmd_files(wasm_dir) > 0:
            candidate_dirs['likec4-wasm'] = wasm_dir
        graphviz_bin = resolve_graphviz_bin_dir() if args.use_dot else None
        if args.use_dot and graphviz_bin is not None:
            dot_dir = candidates_root / 'likec4-dot'
            _prepare_dir(dot_dir)
            dot_code = run_labeled_command(
                'Diagram design stage: LikeC4 (graphviz dot layout)',
                _build_likec4_command(models_dir=models_dir, outdir=dot_dir, use_dot=True),
                cwd=root,
                env=build_env_with_graphviz_bin(graphviz_bin),
            )
            if dot_code == 0 and _count_mmd_files(dot_dir) > 0:
                candidate_dirs['likec4-dot'] = dot_dir
        if not candidate_dirs:
            return 1
        scored = {name: _score_candidate(path) for name, path in candidate_dirs.items()}
        selected_name, tie_break_applied = select_candidate(scored)
        _sync_selected_candidate(candidate_dirs[selected_name], selected_outdir)
        report_payload = {
            'selected': selected_name,
            'selected_outdir': str(selected_outdir),
            'selection': {
                'strategy': 'score_then_preference',
                'tie_break_applied': tie_break_applied,
                'preference_order': ['likec4-dot', 'likec4-wasm'],
            },
            'candidates': {
                name: {'path': str(candidate_dirs[name]), **scored[name]} for name in scored
            },
        }
        _write_json(report_path, report_payload)

    if not args.skip_compare:
        source_index = build_artifact_source_index(
            compare_root=compare_root, compare_scope=compare_scope, repo=root
        )
        code = run_labeled_command(
            'Diagram review stage: Mermaid dagre vs elk',
            _build_compare_command(
                compare_root=compare_root,
                compare_jobs=args.compare_jobs,
                compare_cache=args.compare_cache,
                compare_scope=compare_scope,
            ),
            cwd=root,
        )
        if code != 0:
            return code
        renderer_quality = evaluate_renderer_quality(
            compare_output_root, include_names=set(source_index)
        )
        manifest_payload = build_replacement_manifest(
            compare_output_root=compare_output_root,
            compare_root=compare_root,
            compare_scope=compare_scope,
            repo=root,
            renderer_quality=renderer_quality,
            source_index=source_index,
        )
        _write_json(manifest_path, manifest_payload)

    if report_payload is None:
        report_payload = {'selected': '', 'selection': {}, 'candidates': {}}
    if renderer_quality is not None:
        report_payload['renderer_quality'] = renderer_quality
        if manifest_payload is not None:
            report_payload['replacement_manifest'] = {
                'path': str(manifest_path),
                'summary': manifest_payload.get('summary', {}),
            }
        _write_json(report_path, report_payload)
    _write_showcase(
        showcase_path=showcase_path,
        report_payload=report_payload,
        selected_outdir=selected_outdir,
        renderer_quality=renderer_quality,
        manifest_payload=manifest_payload,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _build_likec4_command(*, models_dir: Path, outdir: Path, use_dot: bool) -> list[str]:
    command = [
        './di-effect',
        'tools',
        'likec4',
        '--',
        'gen',
        'mermaid',
        str(models_dir),
        '--outdir',
        str(outdir),
    ]
    if use_dot:
        command.append('--use-dot')
    return command


def _build_compare_command(
    *,
    compare_root: Path,
    compare_jobs: int | None,
    compare_cache: bool | None,
    compare_scope: list[Path],
) -> list[str]:
    command = build_docs_tool_command('mermaid.layout-compare', '--root', str(compare_root))
    if compare_jobs is not None:
        command.extend(['--jobs', str(compare_jobs)])
    if compare_cache is not None:
        command.append('--cache' if compare_cache else '--no-cache')
    command.extend(str(path) for path in compare_scope)
    return command


def _score_candidate(path: Path) -> dict[str, object]:
    files = list(path.glob('*.mmd'))
    if not files:
        return {
            'score': 0.0,
            'files': 0,
            'nodes': 0,
            'edges': 0,
            'back_edges': 0,
            'long_labels': 0,
            'hubs': 0,
            'avg_density': 0.0,
        }
    totals = {'nodes': 0, 'edges': 0, 'back_edges': 0, 'long_labels': 0, 'hubs': 0}
    for file_path in files:
        metrics = score_mermaid_text(read_text(file_path, encoding='utf-8'))
        for key in totals:
            totals[key] += metrics[key]
    avg_density = float(totals['edges']) / float(max(totals['nodes'], 1))
    back_edge_ratio = float(totals['back_edges']) / float(max(totals['edges'], 1))
    score = (
        100.0
        - back_edge_ratio * 40.0
        - max(0.0, avg_density - 1.5) * 12.0
        - float(totals['long_labels']) * 0.8
        - float(totals['hubs']) * 2.5
    )
    return {
        'score': round(max(0.0, min(100.0, score)), 2),
        'files': len(files),
        **totals,
        'avg_density': round(avg_density, 4),
    }


def _prepare_dir(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


def _sync_selected_candidate(source: Path, destination: Path) -> None:
    shutil.rmtree(destination, ignore_errors=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)


def _count_mmd_files(path: Path) -> int:
    return len(list(path.glob('*.mmd')))


def _repo_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _write_json(path: Path, payload: dict[str, object]) -> None:
    write_json_document(
        path,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _write_showcase(
    *,
    showcase_path: Path,
    report_payload: dict[str, object],
    selected_outdir: Path,
    renderer_quality: dict[str, object] | None,
    manifest_payload: dict[str, object] | None,
) -> None:
    lines = [
        '# Mermaid Layout Showcase',
        '',
        '- Selected candidate: `{}`'.format(report_payload.get('selected', '')),
    ]
    if renderer_quality is not None:
        summary = mapping_or_empty(renderer_quality.get('summary'))
        lines.append('- Preferred renderer: `{}`'.format(summary.get('preferred_renderer', '')))
    if manifest_payload is not None:
        summary = mapping_or_empty(manifest_payload.get('summary'))
        lines.append(
            '- Source mappings: `{}` mapped, `{}` unmapped'.format(
                summary.get('mapped_files', 0), summary.get('unmapped_files', 0)
            )
        )
    selected_paths = sorted(selected_outdir.glob('*.mmd'))[:12] if selected_outdir.is_dir() else []
    lines.extend(f'- [{path.name}]({path.as_posix()})' for path in selected_paths)
    write_text(showcase_path, '\n'.join(lines) + '\n', encoding='utf-8', ensure_parent=True)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
