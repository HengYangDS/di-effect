"""Run an autonomous diagram-design workflow with LikeC4 and Mermaid checks."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from pathlib import PosixPath
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_DIAGRAM_DESIGN_CANDIDATES_DIR
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_DIAGRAM_DESIGN_REPLACEMENT_MANIFEST_JSON,
)
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_DIAGRAM_DESIGN_REPORT_JSON
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_DIAGRAM_DESIGN_SHOWCASE_MARKDOWN
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_LAYOUT_COMPARE_DIR
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_LIKEC4_BEST_DIR
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    models_dir='tools/likec4/models',
    candidates_root=DOCS_DIAGRAM_DESIGN_CANDIDATES_DIR,
    selected_outdir=DOCS_MERMAID_LIKEC4_BEST_DIR,
    report_path=DOCS_DIAGRAM_DESIGN_REPORT_JSON,
    showcase_path=DOCS_DIAGRAM_DESIGN_SHOWCASE_MARKDOWN,
    manifest_path=DOCS_DIAGRAM_DESIGN_REPLACEMENT_MANIFEST_JSON,
    compare_root='examples',
    compare_scope=['examples/README.md'],
    compare_jobs=None,
    compare_cache=None,
    use_dot=True,
    skip_likec4=False,
    skip_compare=True,
)

_NODE_RE = re.compile(r'^\s*([A-Za-z0-9_]+)@\{')
_EDGE_RE = re.compile(r'^\s*([A-Za-z0-9_]+)\s*-[.\-]*>\s*([A-Za-z0-9_]+)')
_LABEL_RE = re.compile(r'label:\s*"([^"]+)"')

_COMMON_GRAPHVIZ_BIN_CANDIDATES = (
    Path('/opt/homebrew/bin'),
    Path('/usr/local/bin'),
    Path('/opt/local/bin'),
)

_CANDIDATE_TIE_PREFERENCE = {
    'likec4-dot': 2,
    'likec4-wasm': 1,
}

_RENDERER_TIE_PREFERENCE = {
    'elk': 2,
    'dagre': 1,
}

_TRANSLATE_RE = re.compile(r'translate\(\s*([-\d.]+)(?:[,\s]+([-\d.]+))?\s*\)')
_NUMBER_RE = re.compile(r'-?\d+(?:\.\d+)?')
_FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
_FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')

# ============================================================================
# CLI
# ============================================================================

COMPARE_SCOPE_ARGUMENT = typer.Argument(
    None,
    help='Markdown files/directories for Mermaid A/B comparison.',
)

app = typer.Typer(
    help='Run diagram design workflow (LikeC4 + Mermaid review).', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    models_dir: str = typer.Option(
        _DEFAULTS.models_dir,
        '--models-dir',
        help='LikeC4 model directory.',
    ),
    candidates_root: str = typer.Option(
        _DEFAULTS.candidates_root,
        '--candidates-root',
        help='Root directory for generated layout candidates.',
    ),
    selected_outdir: str = typer.Option(
        _DEFAULTS.selected_outdir,
        '--selected-outdir',
        help='Final output directory for the selected best candidate.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='JSON report path for candidate scores and selected result.',
    ),
    showcase_path: str = typer.Option(
        _DEFAULTS.showcase_path,
        '--showcase-path',
        help='Markdown showcase path for generated comparison/result links.',
    ),
    manifest_path: str = typer.Option(
        _DEFAULTS.manifest_path,
        '--manifest-path',
        help='JSON manifest path mapping best SVG artifacts back to Mermaid source blocks.',
    ),
    compare_root: str = typer.Option(
        _DEFAULTS.compare_root,
        '--compare-root',
        help='Root directory for Mermaid layout A/B comparison.',
    ),
    compare_jobs: Optional[int] = typer.Option(
        _DEFAULTS.compare_jobs,
        '--compare-jobs',
        help='Parallel jobs for Mermaid layout comparison render.',
    ),
    compare_cache: Optional[bool] = typer.Option(
        _DEFAULTS.compare_cache,
        '--compare-cache/--no-compare-cache',
        help='Enable/disable cache in Mermaid layout comparison.',
    ),
    use_dot: bool = typer.Option(
        _DEFAULTS.use_dot,
        '--use-dot/--no-use-dot',
        help='Try Graphviz-backed LikeC4 layout candidate when dot/unflatten are available.',
    ),
    skip_likec4: bool = typer.Option(
        _DEFAULTS.skip_likec4,
        '--skip-likec4',
        help='Skip LikeC4 Mermaid generation stage.',
    ),
    skip_compare: bool = typer.Option(
        _DEFAULTS.skip_compare,
        '--skip-compare/--no-skip-compare',
        help='Skip Mermaid layout A/B comparison stage.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    compare_scope: List[Path] = COMPARE_SCOPE_ARGUMENT,
) -> int:
    """Run a practical diagram design workflow."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        models_dir=models_dir,
        candidates_root=candidates_root,
        selected_outdir=selected_outdir,
        report_path=report_path,
        showcase_path=showcase_path,
        manifest_path=manifest_path,
        compare_root=compare_root,
        compare_jobs=compare_jobs,
        compare_cache=compare_cache,
        use_dot=use_dot,
        skip_likec4=skip_likec4,
        skip_compare=skip_compare,
        compare_scope=compare_scope,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute autonomous workflow stages."""
    root = repo_root()
    models_dir = normalize_path(Path(args.models_dir), root)
    candidates_root = normalize_path(Path(args.candidates_root), root)
    selected_outdir = normalize_path(Path(args.selected_outdir), root)
    report_path = normalize_path(Path(args.report_path), root)
    showcase_path = normalize_path(Path(args.showcase_path), root)
    manifest_path_value = getattr(args, 'manifest_path', _DEFAULTS.manifest_path)
    manifest_path = normalize_path(Path(manifest_path_value), root)
    compare_root = normalize_path(Path(args.compare_root), root)
    scope = args.compare_scope or [Path(item) for item in _DEFAULTS.compare_scope]
    report_payload: Optional[Dict[str, object]] = None
    renderer_quality: Optional[Dict[str, object]] = None
    manifest_payload: Optional[Dict[str, object]] = None
    source_index: Optional[Dict[str, Dict[str, object]]] = None
    compare_output_root = root / DOCS_MERMAID_LAYOUT_COMPARE_DIR

    if not models_dir.is_dir() and not args.skip_likec4:
        emit_line(f'LikeC4 model directory not found: {models_dir}')
        return 1

    candidate_dirs: Dict[str, Path] = {}
    if not args.skip_likec4:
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
        graphviz_bin = _resolve_graphviz_bin_dir() if args.use_dot else None
        if args.use_dot and graphviz_bin is not None:
            dot_dir = candidates_root / 'likec4-dot'
            _prepare_dir(dot_dir)
            dot_code = run_labeled_command(
                'Diagram design stage: LikeC4 (graphviz dot layout)',
                _build_likec4_command(models_dir=models_dir, outdir=dot_dir, use_dot=True),
                cwd=root,
                env=_build_env_with_graphviz_bin(graphviz_bin),
            )
            if dot_code == 0 and _count_mmd_files(dot_dir) > 0:
                candidate_dirs['likec4-dot'] = dot_dir
        elif args.use_dot:
            emit_line(
                'Graphviz dot/unflatten not found on PATH or DI_EFFECT_GRAPHVIZ_BIN; '
                'skipping dot layout candidate.'
            )

        if not candidate_dirs:
            emit_line('No LikeC4 Mermaid candidates were generated.')
            return 1

        scored = {name: _score_candidate(path) for name, path in candidate_dirs.items()}
        selected_name, tie_break_applied = _select_candidate(scored)
        _sync_selected_candidate(candidate_dirs[selected_name], selected_outdir)
        report_payload = {
            'selected': selected_name,
            'selected_outdir': str(selected_outdir),
            'selection': {
                'strategy': 'score_then_preference',
                'tie_break_applied': tie_break_applied,
                'preference_order': [
                    name
                    for name, _rank in sorted(
                        _CANDIDATE_TIE_PREFERENCE.items(),
                        key=lambda item: item[1],
                        reverse=True,
                    )
                ],
            },
            'candidates': {
                name: {
                    'path': str(candidate_dirs[name]),
                    **scored[name],
                }
                for name in scored
            },
        }
        _write_report(
            report_path=report_path,
            payload=report_payload,
        )
        emit_line('Selected best candidate: {0}'.format(selected_name))
        emit_line('Best Mermaid output: {0}'.format(selected_outdir))
        emit_line('Design report: {0}'.format(report_path))

    if not args.skip_compare:
        source_index = _build_artifact_source_index(
            compare_root=compare_root,
            compare_scope=scope,
            repo=root,
        )
        code = run_labeled_command(
            'Diagram review stage: Mermaid dagre vs elk',
            _build_compare_command(
                compare_root=compare_root,
                compare_jobs=args.compare_jobs,
                compare_cache=args.compare_cache,
                compare_scope=scope,
            ),
            cwd=root,
        )
        if code != 0:
            return code
        renderer_quality = _evaluate_renderer_quality(
            compare_output_root,
            include_names=set(source_index),
        )
        manifest_payload = _build_replacement_manifest(
            compare_output_root=compare_output_root,
            compare_root=compare_root,
            compare_scope=scope,
            repo=root,
            renderer_quality=renderer_quality,
            source_index=source_index,
        )
        _write_report(report_path=manifest_path, payload=manifest_payload)
        preferred = renderer_quality.get('summary', {}).get('preferred_renderer', '')
        if preferred:
            emit_line('Renderer quality preferred: {0}'.format(preferred))
        emit_line('Replacement manifest: {0}'.format(manifest_path))
    if report_payload is not None and renderer_quality is not None:
        report_payload['renderer_quality'] = renderer_quality
        if manifest_payload is not None:
            report_payload['replacement_manifest'] = {
                'path': str(manifest_path),
                'summary': manifest_payload.get('summary', {}),
            }
        _write_report(report_path=report_path, payload=report_payload)

    emit_line('Diagram design workflow completed.')
    if not args.skip_compare:
        emit_line(
            'Mermaid layout comparison output: {0}'.format(DOCS_MERMAID_LAYOUT_COMPARE_DIR),
        )
    if report_payload is not None:
        _write_showcase(
            showcase_path=showcase_path,
            report_payload=report_payload,
            compare_output_root=root / DOCS_MERMAID_LAYOUT_COMPARE_DIR,
            selected_outdir=selected_outdir,
            renderer_quality=renderer_quality,
            manifest_payload=manifest_payload,
        )
        emit_line('Design showcase: {0}'.format(showcase_path))
    return 0


def _build_likec4_command(*, models_dir: Path, outdir: Path, use_dot: bool) -> List[str]:
    """Build command for LikeC4 Mermaid generation."""
    command = [
        sys.executable,
        '-m',
        'di_effect_tooling.tools.likec4',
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
    compare_jobs: Optional[int],
    compare_cache: Optional[bool],
    compare_scope: List[Path],
) -> List[str]:
    """Build command for Mermaid layout comparison."""
    command = build_module_command(
        'scripts.run.run_mermaid_layout_compare',
        '--root',
        str(compare_root),
    )
    if compare_jobs is not None:
        command.extend(['--jobs', str(compare_jobs)])
    if compare_cache is not None:
        command.append('--cache' if compare_cache else '--no-cache')
    command.extend([str(path) for path in compare_scope])
    return command


def _prepare_dir(path: Path) -> None:
    """Prepare a clean directory."""
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)


def _sync_selected_candidate(source: Path, destination: Path) -> None:
    """Sync selected candidate directory to destination."""
    shutil.rmtree(destination, ignore_errors=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)


def _count_mmd_files(path: Path) -> int:
    """Count generated Mermaid .mmd files."""
    return len(list(path.glob('*.mmd')))


def _graphviz_ready() -> bool:
    """Return whether required Graphviz executables are available."""
    return _resolve_graphviz_bin_dir() is not None


def _resolve_graphviz_bin_dir() -> Optional[Path]:
    """Resolve Graphviz bin directory from PATH or common install locations."""
    override = _resolve_graphviz_bin_override(os.getenv('DI_EFFECT_GRAPHVIZ_BIN', ''))
    if override is not None:
        return override
    dot_from_path = find_executable('dot')
    unflatten_from_path = find_executable('unflatten')
    if dot_from_path and unflatten_from_path:
        return Path(dot_from_path).resolve().parent
    for candidate in _iter_graphviz_bin_candidates():
        resolved = _resolve_graphviz_bin_override(str(candidate))
        if resolved is not None:
            return resolved
    return None


def _build_env_with_graphviz_bin(graphviz_bin: Path) -> Dict[str, str]:
    """Build environment with Graphviz bin prepended to PATH."""
    env = dict(os.environ)
    current_path = env.get('PATH', '')
    path_parts = current_path.split(os.pathsep) if current_path else []
    graphviz_text = str(graphviz_bin)
    if graphviz_text not in path_parts:
        env['PATH'] = graphviz_text + os.pathsep + current_path
    return env


def _resolve_graphviz_bin_override(raw: str) -> Optional[Path]:
    """Resolve a Graphviz override directory when it contains dot and unflatten."""
    token = str(raw or '').strip()
    if not token:
        return None
    resolved = _resolve_graphviz_bin_candidate(_path_from_text(token).expanduser())
    if resolved is not None:
        return resolved
    resolved_command = find_executable(token)
    if resolved_command:
        return _resolve_graphviz_bin_candidate(_path_from_text(resolved_command))
    return None


def _iter_graphviz_bin_candidates() -> List[Path]:
    """Return plausible Graphviz bin directories across supported host platforms."""
    candidates: List[Path] = []
    for env_key in ('ProgramW6432', 'PROGRAMFILES', 'ProgramFiles(x86)'):
        raw = str(os.environ.get(env_key) or '').strip()
        if not raw:
            continue
        candidate = _path_from_text(raw) / 'Graphviz' / 'bin'
        if candidate not in candidates:
            candidates.append(candidate)
    for candidate in _COMMON_GRAPHVIZ_BIN_CANDIDATES:
        if candidate not in candidates:
            candidates.append(candidate)
    return candidates


def _path_from_text(raw: str) -> Path:
    """Return one host-safe path object from raw text.

    Tests may monkeypatch ``os.name`` to exercise Windows branches on POSIX hosts. In that
    case ``Path(...)`` can try to instantiate ``WindowsPath`` and fail. Fall back to
    ``PosixPath`` so repository-local fixtures remain addressable under the current host.
    """
    if os.name == 'nt' and sys.platform != 'win32':
        return PosixPath(raw)
    try:
        return Path(raw)
    except NotImplementedError:
        return PosixPath(raw)


def _resolve_graphviz_bin_candidate(candidate: Path) -> Optional[Path]:
    """Resolve a Graphviz bin directory from one candidate path."""
    if candidate.is_file():
        candidate = candidate.parent
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    if not resolved.is_dir():
        return None
    suffix = '.exe' if os.name == 'nt' else ''
    required = (resolved / f'dot{suffix}', resolved / f'unflatten{suffix}')
    if all(path.exists() and path.is_file() for path in required):
        return resolved
    return None


def _score_candidate(path: Path) -> Dict[str, object]:
    """Score a candidate Mermaid directory for readability."""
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
    total_nodes = 0
    total_edges = 0
    total_back_edges = 0
    total_long_labels = 0
    total_hubs = 0
    for file_path in files:
        text = read_text(file_path, encoding='utf-8')
        metrics = _score_mermaid_text(text)
        total_nodes += metrics['nodes']
        total_edges += metrics['edges']
        total_back_edges += metrics['back_edges']
        total_long_labels += metrics['long_labels']
        total_hubs += metrics['hubs']
    avg_density = float(total_edges) / float(max(total_nodes, 1))
    back_edge_ratio = float(total_back_edges) / float(max(total_edges, 1))
    score = 100.0
    score -= back_edge_ratio * 40.0
    score -= max(0.0, avg_density - 1.5) * 12.0
    score -= float(total_long_labels) * 0.8
    score -= float(total_hubs) * 2.5
    score = max(0.0, min(100.0, score))
    return {
        'score': round(score, 2),
        'files': len(files),
        'nodes': total_nodes,
        'edges': total_edges,
        'back_edges': total_back_edges,
        'long_labels': total_long_labels,
        'hubs': total_hubs,
        'avg_density': round(avg_density, 4),
    }


def _select_candidate(scored: Dict[str, Dict[str, object]]) -> Tuple[str, bool]:
    """Select candidate by score, then deterministic preference for ties."""
    selected = max(
        scored,
        key=lambda name: (
            float(scored[name]['score']),
            _CANDIDATE_TIE_PREFERENCE.get(name, 0),
            name,
        ),
    )
    selected_score = float(scored[selected]['score'])
    tie_break_applied = (
        sum(1 for metrics in scored.values() if float(metrics['score']) == selected_score) > 1
    )
    return selected, tie_break_applied


def _evaluate_renderer_quality(
    compare_output_root: Path,
    *,
    include_names: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Evaluate dagre/elk SVG quality and copy best artifacts."""
    dagre_dir = compare_output_root / 'dagre'
    elk_dir = compare_output_root / 'elk'
    best_dir = compare_output_root / 'best'
    shutil.rmtree(best_dir, ignore_errors=True)
    best_dir.mkdir(parents=True, exist_ok=True)

    dagre_files = (
        {path.name: path for path in dagre_dir.glob('*.svg')} if dagre_dir.is_dir() else {}
    )
    elk_files = {path.name: path for path in elk_dir.glob('*.svg')} if elk_dir.is_dir() else {}
    shared_names = sorted(set(dagre_files) & set(elk_files))
    if include_names is not None:
        shared_names = [name for name in shared_names if name in include_names]
    per_file: Dict[str, Dict[str, object]] = {}
    renderer_counts = {'dagre': 0, 'elk': 0}
    dagre_scores: List[float] = []
    elk_scores: List[float] = []

    for name in shared_names:
        dagre_metrics = _score_svg_layout(dagre_files[name])
        elk_metrics = _score_svg_layout(elk_files[name])
        dagre_scores.append(float(dagre_metrics['score']))
        elk_scores.append(float(elk_metrics['score']))
        selected_renderer, tie_break = _select_renderer_by_quality(
            dagre_metrics=dagre_metrics,
            elk_metrics=elk_metrics,
        )
        renderer_counts[selected_renderer] += 1
        selected_source = dagre_files[name] if selected_renderer == 'dagre' else elk_files[name]
        shutil.copy2(selected_source, best_dir / name)
        per_file[name] = {
            'selected_renderer': selected_renderer,
            'tie_break_applied': tie_break,
            'dagre': dagre_metrics,
            'elk': elk_metrics,
        }

    avg_dagre = (sum(dagre_scores) / len(dagre_scores)) if dagre_scores else 0.0
    avg_elk = (sum(elk_scores) / len(elk_scores)) if elk_scores else 0.0
    preferred_renderer, _tie = _select_renderer(dagre_score=avg_dagre, elk_score=avg_elk)
    return {
        'summary': {
            'files_compared': len(shared_names),
            'selected_counts': renderer_counts,
            'average_score': {
                'dagre': round(avg_dagre, 3),
                'elk': round(avg_elk, 3),
            },
            'preferred_renderer': preferred_renderer,
            'best_output_dir': str(best_dir),
        },
        'files': per_file,
    }


def _build_replacement_manifest(
    *,
    compare_output_root: Path,
    compare_root: Path,
    compare_scope: List[Path],
    repo: Path,
    renderer_quality: Dict[str, object],
    source_index: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, object]:
    """Build a manifest mapping selected SVG artifacts to source Mermaid blocks."""
    if source_index is None:
        source_index = _build_artifact_source_index(
            compare_root=compare_root,
            compare_scope=compare_scope,
            repo=repo,
        )
    per_file_quality = renderer_quality.get('files', {})
    entries: Dict[str, Dict[str, object]] = {}
    mapped = 0
    unmapped = 0
    for svg_name in sorted(per_file_quality):
        metrics = per_file_quality.get(svg_name, {})
        source = source_index.get(svg_name)
        if source is None:
            mapped_source = {'source_file': '', 'block_index': 0, 'start_line': 0}
            unmapped += 1
        else:
            mapped_source = source
            mapped += 1
        entries[svg_name] = {
            **mapped_source,
            'selected_renderer': metrics.get('selected_renderer', ''),
            'tie_break_applied': metrics.get('tie_break_applied', False),
            'best_svg': (compare_output_root / 'best' / svg_name).as_posix(),
            'dagre_svg': (compare_output_root / 'dagre' / svg_name).as_posix(),
            'elk_svg': (compare_output_root / 'elk' / svg_name).as_posix(),
            'dagre': metrics.get('dagre', {}),
            'elk': metrics.get('elk', {}),
        }
    return {
        'summary': {
            'total_files': len(entries),
            'mapped_files': mapped,
            'unmapped_files': unmapped,
            'compare_root': str(compare_root),
            'compare_scope': [path.as_posix() for path in compare_scope],
        },
        'entries': entries,
    }


def _build_artifact_source_index(
    *,
    compare_root: Path,
    compare_scope: List[Path],
    repo: Path,
) -> Dict[str, Dict[str, object]]:
    """Build index: rendered SVG filename -> source markdown Mermaid block metadata."""
    markdown_files = _resolve_compare_markdown_files(
        compare_root=compare_root,
        compare_scope=compare_scope,
        repo=repo,
    )
    source_index: Dict[str, Dict[str, object]] = {}
    for markdown_path in markdown_files:
        rel_path = markdown_path.relative_to(repo)
        start_lines = _extract_mermaid_block_start_lines(markdown_path)
        for block_index, start_line in enumerate(start_lines, 1):
            svg_name = _artifact_svg_name(rel_path=rel_path, index=block_index)
            source_index[svg_name] = {
                'source_file': rel_path.as_posix(),
                'block_index': block_index,
                'start_line': start_line,
            }
    return source_index


def _resolve_compare_markdown_files(
    *,
    compare_root: Path,
    compare_scope: List[Path],
    repo: Path,
) -> List[Path]:
    """Resolve markdown files in the same way as Mermaid compare rendering input."""
    normalized_scope = [normalize_path(path, repo) for path in compare_scope]
    if not normalized_scope:
        normalized_scope = [compare_root]
    return resolve_doc_paths(
        repo,
        paths=normalized_scope,
        repo_root=repo,
        skip_roots=DEFAULT_SKIP_ROOTS,
        skip_parts=DEFAULT_SKIP_PARTS,
    )


def _extract_mermaid_block_start_lines(path: Path) -> List[int]:
    """Extract Mermaid block start line numbers from markdown file."""
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []
    start_lines: List[int] = []
    current_start_line = 0
    in_mermaid = False
    fence_char = ''
    fence_len = 0

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if not in_mermaid:
            match = _FENCE_START_RE.match(stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                current_start_line = line_no + 1
                in_mermaid = True
            continue

        end_match = _FENCE_END_RE.match(stripped)
        if (
            end_match
            and end_match.group(1)[0] == fence_char
            and len(end_match.group(1)) >= fence_len
        ):
            start_lines.append(current_start_line)
            current_start_line = 0
            in_mermaid = False
            fence_char = ''
            fence_len = 0
    return start_lines


def _artifact_svg_name(*, rel_path: Path, index: int) -> str:
    """Build rendered SVG artifact filename from source relative path and block index."""
    digest = hashlib.sha256(f'{rel_path.as_posix()}:{index}'.encode('utf-8')).hexdigest()[:12]
    stem = rel_path.stem.replace(' ', '_')
    return f'{stem}_{index:02d}_{digest}.svg'


def _score_svg_layout(path: Path) -> Dict[str, object]:
    """Score a rendered Mermaid SVG by layout geometry heuristics."""
    try:
        root = ET.fromstring(read_text(path, encoding='utf-8'))
    except (ET.ParseError, OSError):
        return {
            'score': 0.0,
            'nodes': 0,
            'overlaps': 0,
            'crossings': 0,
            'coverage': 0.0,
            'aspect_ratio': 0.0,
        }
    canvas_w, canvas_h = _parse_canvas_size(root)
    rects = _extract_node_rects(root)
    segments = _extract_edge_segments(root)
    polylines = _extract_edge_polylines(root)
    overlaps = _count_rect_overlaps(rects)
    crossings = _count_segment_crossings(segments)
    edge_node_hits = _count_edge_node_intersections(polylines, rects)

    if canvas_w <= 0.0 or canvas_h <= 0.0:
        canvas_w = 1.0
        canvas_h = 1.0
    if rects:
        min_x = min(item[0] for item in rects)
        min_y = min(item[1] for item in rects)
        max_x = max(item[0] + item[2] for item in rects)
        max_y = max(item[1] + item[3] for item in rects)
        bbox_area = max(0.0, max_x - min_x) * max(0.0, max_y - min_y)
    else:
        bbox_area = 0.0
    canvas_area = max(1.0, canvas_w * canvas_h)
    coverage = bbox_area / canvas_area
    aspect_ratio = canvas_w / max(canvas_h, 1.0)
    # Aim for moderate coverage and avoid extremely compressed aspect ratios.
    coverage_penalty = min(18.0, abs(coverage - 0.45) * 30.0)
    aspect_penalty = _aspect_ratio_penalty(aspect_ratio)
    crossing_penalty = float(crossings) / float(max(len(segments), 1)) * 35.0 if segments else 0.0
    score = 100.0
    score -= float(overlaps) * 12.0
    score -= float(edge_node_hits) * 9.0
    score -= crossing_penalty
    score -= coverage_penalty
    score -= aspect_penalty
    score = max(0.0, min(100.0, score))
    return {
        'score': round(score, 3),
        'nodes': len(rects),
        'overlaps': overlaps,
        'crossings': crossings,
        'edge_node_hits': edge_node_hits,
        'coverage': round(coverage, 4),
        'aspect_ratio': round(aspect_ratio, 4),
    }


def _parse_canvas_size(root: ET.Element) -> Tuple[float, float]:
    """Parse canvas width/height from SVG root."""
    view_box = root.attrib.get('viewBox', '')
    view_box_values = [_to_float(item) for item in view_box.split()]
    if len(view_box_values) == 4 and view_box_values[2] and view_box_values[3]:
        return max(1.0, view_box_values[2]), max(1.0, view_box_values[3])
    width = _to_float(root.attrib.get('width', '0'))
    height = _to_float(root.attrib.get('height', '0'))
    return max(1.0, width), max(1.0, height)


def _extract_node_rects(root: ET.Element) -> List[Tuple[float, float, float, float]]:
    """Extract node rectangles from Mermaid SVG."""
    rects: List[Tuple[float, float, float, float]] = []
    for group in root.iter():
        if not str(group.tag).endswith('g'):
            continue
        group_class = group.attrib.get('class', '')
        if 'node' not in group_class.split():
            continue
        tx, ty = _parse_translate(group.attrib.get('transform', ''))
        rect = next((item for item in group if str(item.tag).endswith('rect')), None)
        if rect is None:
            continue
        x = tx + _to_float(rect.attrib.get('x', '0'))
        y = ty + _to_float(rect.attrib.get('y', '0'))
        w = _to_float(rect.attrib.get('width', '0'))
        h = _to_float(rect.attrib.get('height', '0'))
        if w > 0 and h > 0:
            rects.append((x, y, w, h))
    return rects


def _extract_edge_segments(
    root: ET.Element,
) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Extract coarse line segments from Mermaid edge paths."""
    segments: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
    for points in _extract_edge_polylines(root):
        if len(points) < 2:
            continue
        segments.append((points[0], points[-1]))
    return segments


def _extract_edge_polylines(root: ET.Element) -> List[List[Tuple[float, float]]]:
    """Extract coarse polylines from Mermaid edge paths."""
    polylines: List[List[Tuple[float, float]]] = []
    for path in _iter_edge_path_elements(root):
        points = _path_to_points(path.attrib.get('d', ''))
        if len(points) >= 2:
            polylines.append(points)
    return polylines


def _iter_edge_path_elements(root: ET.Element) -> List[ET.Element]:
    """Return Mermaid SVG path elements that represent graph edges."""
    elements: List[ET.Element] = []
    for path in root.iter():
        if not str(path.tag).endswith('path'):
            continue
        classes = path.attrib.get('class', '')
        if classes:
            is_edge_path = (
                'flowchart-link' in classes.split()
                or path.attrib.get('data-edge') == 'true'
                or path.attrib.get('data-et') == 'edge'
            )
            if not is_edge_path:
                continue
        elements.append(path)
    return elements


def _path_to_points(d_attr: str) -> List[Tuple[float, float]]:
    """Convert SVG path d-string to a coarse polyline."""
    values = [_to_float(item) for item in _NUMBER_RE.findall(d_attr)]
    if len(values) < 4:
        return []
    points: List[Tuple[float, float]] = []
    for index in range(0, len(values) - 1, 2):
        point = (values[index], values[index + 1])
        if points and points[-1] == point:
            continue
        points.append(point)
    return points


def _parse_translate(transform: str) -> Tuple[float, float]:
    """Parse translate(x,y) from SVG transform."""
    match = _TRANSLATE_RE.search(transform)
    if not match:
        return 0.0, 0.0
    x = _to_float(match.group(1))
    y = _to_float(match.group(2) or '0')
    return x, y


def _to_float(raw: str) -> float:
    """Convert numeric text (optionally suffixed) into float."""
    numbers = _NUMBER_RE.findall(raw or '')
    if not numbers:
        return 0.0
    try:
        return float(numbers[0])
    except ValueError:
        return 0.0


def _count_rect_overlaps(rects: List[Tuple[float, float, float, float]]) -> int:
    """Count overlapping rectangle pairs."""
    overlaps = 0
    for idx, rect_a in enumerate(rects):
        ax0, ay0, aw, ah = rect_a
        ax1 = ax0 + aw
        ay1 = ay0 + ah
        for rect_b in rects[idx + 1 :]:
            bx0, by0, bw, bh = rect_b
            bx1 = bx0 + bw
            by1 = by0 + bh
            if min(ax1, bx1) > max(ax0, bx0) and min(ay1, by1) > max(ay0, by0):
                overlaps += 1
    return overlaps


def _count_segment_crossings(
    segments: List[Tuple[Tuple[float, float], Tuple[float, float]]],
) -> int:
    """Count proper intersections between segments."""
    crossings = 0
    for idx, seg_a in enumerate(segments):
        for seg_b in segments[idx + 1 :]:
            if _segments_intersect(seg_a, seg_b):
                crossings += 1
    return crossings


def _count_edge_node_intersections(
    polylines: List[List[Tuple[float, float]]],
    rects: List[Tuple[float, float, float, float]],
) -> int:
    """Count edge polylines crossing node rectangles (excluding path endpoints)."""
    hits = 0
    for points in polylines:
        if len(points) < 2:
            continue
        start = points[0]
        end = points[-1]
        source_idx = _nearest_rect_index(start, rects)
        target_idx = _nearest_rect_index(end, rects)
        for rect_index, rect in enumerate(rects):
            if rect_index in (source_idx, target_idx):
                continue
            if _point_in_rect(start, rect) or _point_in_rect(end, rect):
                continue
            if _polyline_intersects_rect(points, rect):
                hits += 1
    return hits


def _point_in_rect(point: Tuple[float, float], rect: Tuple[float, float, float, float]) -> bool:
    """Return True when a point lies inside a rectangle."""
    x, y = point
    rx, ry, rw, rh = rect
    return rx <= x <= (rx + rw) and ry <= y <= (ry + rh)


def _nearest_rect_index(
    point: Tuple[float, float],
    rects: List[Tuple[float, float, float, float]],
) -> Optional[int]:
    """Return index of the rectangle whose center is closest to the given point."""
    best_index: Optional[int] = None
    best_distance = 0.0
    for index, rect in enumerate(rects):
        rx, ry, rw, rh = rect
        cx = rx + (rw / 2.0)
        cy = ry + (rh / 2.0)
        distance = ((point[0] - cx) ** 2) + ((point[1] - cy) ** 2)
        if best_index is None or distance < best_distance:
            best_index = index
            best_distance = distance
    return best_index


def _segment_intersects_rect(
    segment: Tuple[Tuple[float, float], Tuple[float, float]],
    rect: Tuple[float, float, float, float],
) -> bool:
    """Return True when a segment intersects a rectangle boundary."""
    rx, ry, rw, rh = rect
    corners = [
        (rx, ry),
        (rx + rw, ry),
        (rx + rw, ry + rh),
        (rx, ry + rh),
    ]
    edges = [
        (corners[0], corners[1]),
        (corners[1], corners[2]),
        (corners[2], corners[3]),
        (corners[3], corners[0]),
    ]
    return any(_segments_intersect(segment, edge) for edge in edges)


def _polyline_intersects_rect(
    points: List[Tuple[float, float]],
    rect: Tuple[float, float, float, float],
) -> bool:
    """Return True when any polyline segment intersects a rectangle boundary."""
    for start, end in zip(points, points[1:]):
        if _point_in_rect(start, rect) and _point_in_rect(end, rect):
            continue
        if _segment_intersects_rect((start, end), rect):
            return True
    return False


def _aspect_ratio_penalty(aspect_ratio: float) -> float:
    """Return aspect-ratio penalty that tolerates standard wide flowcharts."""
    if aspect_ratio < 0.8:
        return (0.8 - aspect_ratio) * 20.0
    if aspect_ratio > 6.0:
        return (aspect_ratio - 6.0) * 6.0
    return 0.0


def _segments_intersect(
    seg_a: Tuple[Tuple[float, float], Tuple[float, float]],
    seg_b: Tuple[Tuple[float, float], Tuple[float, float]],
) -> bool:
    """Return True when two segments properly intersect."""
    p1, p2 = seg_a
    q1, q2 = seg_b
    if p1 in (q1, q2) or p2 in (q1, q2):
        return False
    o1 = _orientation(p1, p2, q1)
    o2 = _orientation(p1, p2, q2)
    o3 = _orientation(q1, q2, p1)
    o4 = _orientation(q1, q2, p2)
    return o1 != o2 and o3 != o4


def _orientation(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> int:
    """Return orientation sign for three points."""
    value = (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])
    if abs(value) < 1e-9:
        return 0
    return 1 if value > 0 else -1


def _select_renderer(*, dagre_score: float, elk_score: float) -> Tuple[str, bool]:
    """Select renderer by score with deterministic tie preference."""
    if dagre_score > elk_score:
        return 'dagre', False
    if elk_score > dagre_score:
        return 'elk', False
    tie_renderer = max(_RENDERER_TIE_PREFERENCE, key=lambda name: _RENDERER_TIE_PREFERENCE[name])
    return tie_renderer, True


def _select_renderer_by_quality(
    *,
    dagre_metrics: Dict[str, object],
    elk_metrics: Dict[str, object],
) -> Tuple[str, bool]:
    """Select renderer with geometry-first preference before score tie-breaks."""
    dagre_key = _renderer_quality_key('dagre', dagre_metrics)
    elk_key = _renderer_quality_key('elk', elk_metrics)
    if dagre_key > elk_key:
        return 'dagre', False
    if elk_key > dagre_key:
        return 'elk', False
    tie_renderer, _tie = _select_renderer(
        dagre_score=float(dagre_metrics.get('score', 0.0)),
        elk_score=float(elk_metrics.get('score', 0.0)),
    )
    return tie_renderer, True


def _renderer_quality_key(renderer: str, metrics: Dict[str, object]) -> Tuple[float, ...]:
    """Build selection key favoring low-overlap, low-obstruction, low-crossing layouts."""
    overlaps = int(metrics.get('overlaps', 0))
    edge_node_hits = int(metrics.get('edge_node_hits', 0))
    crossings = int(metrics.get('crossings', 0))
    score = float(metrics.get('score', 0.0))
    tie_rank = float(_RENDERER_TIE_PREFERENCE.get(renderer, 0))
    return (
        -float(overlaps),
        -float(edge_node_hits),
        -float(crossings),
        score,
        tie_rank,
    )


def _score_mermaid_text(text: str) -> Dict[str, int]:
    """Extract graph quality metrics from Mermaid text."""
    order: Dict[str, int] = {}
    degree: Dict[str, int] = {}
    edges: List[tuple] = []
    long_labels = 0
    for line in text.splitlines():
        node_match = _NODE_RE.match(line)
        if node_match:
            node_id = node_match.group(1)
            if node_id not in order:
                order[node_id] = len(order)
            degree.setdefault(node_id, 0)
        edge_match = _EDGE_RE.match(line)
        if edge_match:
            src, dst = edge_match.group(1), edge_match.group(2)
            edges.append((src, dst))
            degree[src] = degree.get(src, 0) + 1
            degree[dst] = degree.get(dst, 0) + 1
        for label in _LABEL_RE.findall(line):
            if len(label.strip()) > 24:
                long_labels += 1
    back_edges = 0
    for src, dst in edges:
        if src in order and dst in order and order[dst] < order[src]:
            back_edges += 1
    hubs = sum(1 for value in degree.values() if value > 6)
    return {
        'nodes': len(order),
        'edges': len(edges),
        'back_edges': back_edges,
        'long_labels': long_labels,
        'hubs': hubs,
    }


def _write_report(*, report_path: Path, payload: Dict[str, object]) -> None:
    """Write workflow selection report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        report_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
    )


def _write_showcase(
    *,
    showcase_path: Path,
    report_payload: Dict[str, object],
    compare_output_root: Path,
    selected_outdir: Path,
    renderer_quality: Optional[Dict[str, object]],
    manifest_payload: Optional[Dict[str, object]],
) -> None:
    """Write a Markdown showcase with key scores and artifact links."""
    candidates = report_payload.get('candidates', {})
    selection = report_payload.get('selection', {})
    manifest_info = report_payload.get('replacement_manifest', {})
    dagre_dir = compare_output_root / 'dagre'
    elk_dir = compare_output_root / 'elk'
    dagre_svgs = sorted(dagre_dir.glob('*.svg')) if dagre_dir.is_dir() else []
    elk_svgs = sorted(elk_dir.glob('*.svg')) if elk_dir.is_dir() else []
    best_mmd = sorted(selected_outdir.glob('*.mmd')) if selected_outdir.is_dir() else []

    lines = [
        '# Mermaid Layout Showcase',
        '',
        '- Scope: `docs`, `examples`, `README.md`',
        '- Selected candidate: `{0}`'.format(report_payload.get('selected', '')),
        '- Selection strategy: `{0}`'.format(selection.get('strategy', '')),
        '- Tie-break applied: `{0}`'.format(selection.get('tie_break_applied', False)),
        '- Tie preference: `{0}`'.format(' > '.join(selection.get('preference_order', []))),
        '- LikeC4 best output files: `{0}` `.mmd` files'.format(len(best_mmd)),
        '- Layout artifacts: dagre=`{0}`, elk=`{1}` SVG files'.format(
            len(dagre_svgs),
            len(elk_svgs),
        ),
        '',
        '## Candidate Scores',
        '',
        '| Candidate | Score | Nodes | Edges | BackEdges | LongLabels | Hubs | AvgDensity |',
        '|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in sorted(candidates):
        metrics = candidates[name]
        lines.append(
            '| `{0}` | {1} | {2} | {3} | {4} | {5} | {6} | {7} |'.format(
                name,
                metrics.get('score', ''),
                metrics.get('nodes', ''),
                metrics.get('edges', ''),
                metrics.get('back_edges', ''),
                metrics.get('long_labels', ''),
                metrics.get('hubs', ''),
                metrics.get('avg_density', ''),
            )
        )
    if renderer_quality is not None:
        summary = renderer_quality.get('summary', {})
        avg = summary.get('average_score', {})
        selected_counts = summary.get('selected_counts', {})
        lines.extend(
            [
                '',
                '## Renderer Quality',
                '',
                '- Preferred renderer: `{0}`'.format(summary.get('preferred_renderer', '')),
                '- Files compared: `{0}`'.format(summary.get('files_compared', 0)),
                '- Selected counts: dagre=`{0}`, elk=`{1}`'.format(
                    selected_counts.get('dagre', 0),
                    selected_counts.get('elk', 0),
                ),
                '- Average score: dagre=`{0}`, elk=`{1}`'.format(
                    avg.get('dagre', 0),
                    avg.get('elk', 0),
                ),
                '- Best SVG output: `{0}`'.format(summary.get('best_output_dir', '')),
            ]
        )
    if manifest_payload is not None:
        summary = manifest_payload.get('summary', {})
        lines.extend(
            [
                '- Replacement manifest: `{0}`'.format(manifest_info.get('path', '')),
                '- Source mappings: `{0}` mapped, `{1}` unmapped'.format(
                    summary.get('mapped_files', 0),
                    summary.get('unmapped_files', 0),
                ),
            ]
        )

    lines.extend(
        [
            '',
            '## Side-by-side Samples',
            '',
            '| Diagram | Dagre | ELK |',
            '|---|---|---|',
        ]
    )
    sample_names = [path.name for path in dagre_svgs[:20] if (elk_dir / path.name).exists()]
    for name in sample_names:
        lines.append(
            '| `{0}` | [dagre]({1}) | [elk]({2}) |'.format(
                name,
                (dagre_dir / name).as_posix(),
                (elk_dir / name).as_posix(),
            )
        )

    if manifest_payload is not None:
        entries = manifest_payload.get('entries', {})
        lines.extend(
            [
                '',
                '## Replacement Manifest Samples',
                '',
                '| Diagram | Source | Selected | Best |',
                '|---|---|---|---|',
            ]
        )
        for name in sorted(entries)[:20]:
            item = entries[name]
            source_ref = '{0}:{1}'.format(
                item.get('source_file', ''),
                item.get('block_index', 0),
            )
            lines.append(
                '| `{0}` | `{1}` | `{2}` | [best]({3}) |'.format(
                    name,
                    source_ref,
                    item.get('selected_renderer', ''),
                    item.get('best_svg', ''),
                )
            )

    lines.extend(
        [
            '',
            '## Selected LikeC4 Mermaid Output',
            '',
        ]
    )
    for path in best_mmd[:12]:
        lines.append('- [{0}]({1})'.format(path.name, path.as_posix()))

    showcase_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(showcase_path, '\n'.join(lines) + '\n', encoding='utf-8')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
