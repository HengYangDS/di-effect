"""Run a fast Agentic Mermaid gate focused on changed markdown files."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON,
)
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_DIAGRAM_DESIGN_WORKFLOW_SECONDS_HISTORY_JSON,
)
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    compare_root='.',
    compare_cache=True,
    max_warnings=0,
    max_workflow_seconds=None,
    run_workflow=True,
    workflow_skip_likec4=True,
)

_FAST_SCOPE = ('docs/', 'examples/', 'README.md')
_DEFAULT_CI_WORKFLOW_SECONDS = 6.0
_WORKFLOW_HISTORY_PATH = Path(DOCS_DIAGRAM_DESIGN_WORKFLOW_SECONDS_HISTORY_JSON)
_PIPELINE_REPORT_PATH = Path(DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON)
_MAX_HISTORY_SAMPLES = 60
_MIN_ADAPTIVE_SAMPLES = 5
_DEFAULT_ADAPTIVE_WINDOW = 40
_DEFAULT_ADAPTIVE_TRIM_RATIO = 0.1
_DEFAULT_ADAPTIVE_MAX_SECONDS = 30.0

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional markdown files/directories to gate (defaults to git diff).',
)

app = typer.Typer(
    help='Run fast Agentic Mermaid gate on changed markdown files.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    compare_root: str = typer.Option(
        _DEFAULTS.compare_root,
        '--compare-root',
        help='Root directory used by Mermaid comparison rendering.',
    ),
    compare_cache: bool = typer.Option(
        _DEFAULTS.compare_cache,
        '--compare-cache/--no-compare-cache',
        help='Enable/disable Mermaid compare cache.',
    ),
    max_warnings: int = typer.Option(
        _DEFAULTS.max_warnings,
        '--max-warnings',
        min=0,
        help='Maximum apply warnings allowed before failure.',
    ),
    max_workflow_seconds: Optional[float] = typer.Option(
        _DEFAULTS.max_workflow_seconds,
        '--max-workflow-seconds',
        min=0.0,
        help='Optional performance gate: fail when workflow stage exceeds this many seconds.',
    ),
    run_workflow: bool = typer.Option(
        _DEFAULTS.run_workflow,
        '--run-workflow/--skip-workflow',
        help='Run diagram workflow before dry-run gate.',
    ),
    workflow_skip_likec4: bool = typer.Option(
        _DEFAULTS.workflow_skip_likec4,
        '--workflow-skip-likec4/--workflow-with-likec4',
        help='Skip LikeC4 generation for faster gate execution.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref (defaults to CI_MERGE_REQUEST_DIFF_BASE_SHA or CI_COMMIT_BEFORE_SHA).',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref (defaults to CI_COMMIT_SHA).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run fast Mermaid gate for CI workflows."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        compare_root=compare_root,
        compare_cache=compare_cache,
        max_warnings=max_warnings,
        max_workflow_seconds=max_workflow_seconds,
        run_workflow=run_workflow,
        workflow_skip_likec4=workflow_skip_likec4,
        base=base,
        head=head,
        paths=paths,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute fast Mermaid gate."""
    root = repo_root()
    compare_root = normalize_path(Path(args.compare_root), root)
    history_path = normalize_path(_WORKFLOW_HISTORY_PATH, root)
    history_samples = _read_workflow_history(history_path)
    max_workflow_seconds, threshold_source = _resolve_workflow_threshold(
        max_workflow_seconds=args.max_workflow_seconds,
        compare_cache=args.compare_cache,
        history_samples=history_samples,
    )
    scope = _resolve_scope_paths(
        root=root,
        explicit_paths=args.paths or [],
        base=args.base,
        head=args.head,
    )
    if scope is None:
        emit_line('Unable to resolve changed markdown scope from git diff.')
        return 1
    if not scope:
        emit_line('No Mermaid-gated markdown changes detected; skipping fast gate.')
        return 0

    emit_line('Fast Mermaid gate scope: {0} file(s).'.format(len(scope)))
    if args.run_workflow and max_workflow_seconds is not None:
        emit_line(
            'Fast gate workflow threshold: {0}s (source={1}, history samples={2}).'.format(
                max_workflow_seconds,
                threshold_source,
                len(history_samples),
            )
        )
    command = _build_pipeline_command(
        compare_root=compare_root,
        compare_cache=args.compare_cache,
        max_warnings=args.max_warnings,
        max_workflow_seconds=max_workflow_seconds,
        run_workflow=args.run_workflow,
        workflow_skip_likec4=args.workflow_skip_likec4,
        scope=scope,
    )
    exit_code = run_labeled_command('Agentic Mermaid fast gate', command, cwd=root)
    if args.run_workflow and args.compare_cache:
        report_path = normalize_path(_PIPELINE_REPORT_PATH, root)
        _record_workflow_history(
            history_path=history_path,
            pipeline_report_path=report_path,
        )
    return exit_code


def _build_pipeline_command(
    *,
    compare_root: Path,
    compare_cache: bool,
    max_warnings: int,
    max_workflow_seconds: Optional[float],
    run_workflow: bool,
    workflow_skip_likec4: bool,
    scope: List[str],
) -> List[str]:
    """Build Agentic Mermaid pipeline command for fast gate."""
    command = build_module_command(
        'scripts.run.run_agentic_mermaid_pipeline',
        '--compare-root',
        str(compare_root),
        '--dry-run',
        '--fail-on-pending',
        '--max-warnings',
        str(max_warnings),
    )
    if max_workflow_seconds is not None:
        command.extend(['--max-workflow-seconds', str(max_workflow_seconds)])
    command.append('--run-workflow' if run_workflow else '--skip-workflow')
    command.append('--workflow-skip-likec4' if workflow_skip_likec4 else '--workflow-with-likec4')
    command.append('--compare-cache' if compare_cache else '--no-compare-cache')
    command.extend(scope)
    return command


def _resolve_scope_paths(
    *,
    root: Path,
    explicit_paths: List[Path],
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    """Resolve fast-gate scope paths as repo-relative markdown files."""
    if explicit_paths:
        docs = resolve_doc_paths(
            root,
            paths=[normalize_path(path, root) for path in explicit_paths],
            repo_root=root,
            skip_roots=DEFAULT_SKIP_ROOTS,
            skip_parts=DEFAULT_SKIP_PARTS,
        )
        return _select_scope_paths(root=root, candidates=docs)

    resolved_base, resolved_head = _resolve_diff_refs(base=base, head=head)
    changed = git_changed_files(root, resolved_base, resolved_head)
    if changed is None:
        return None
    candidates = [normalize_path(Path(item), root) for item in changed]
    return _select_scope_paths(root=root, candidates=candidates)


def _resolve_diff_refs(
    *, base: Optional[str], head: Optional[str]
) -> Tuple[Optional[str], Optional[str]]:
    """Resolve diff refs from explicit values or CI environment."""
    if base is None:
        base = (
            os.environ.get('CI_MERGE_REQUEST_DIFF_BASE_SHA')
            or os.environ.get('CI_COMMIT_BEFORE_SHA')
            or None
        )
    if head is None:
        head = os.environ.get('CI_COMMIT_SHA') or None
    return base, head


def _resolve_workflow_threshold(
    *,
    max_workflow_seconds: Optional[float],
    compare_cache: bool,
    history_samples: Optional[List[float]],
) -> Tuple[Optional[float], str]:
    """Resolve workflow performance threshold for CI fast-gate runs."""
    if max_workflow_seconds is not None:
        return max_workflow_seconds, 'cli'
    if not compare_cache:
        return None, 'disabled_no_cache'
    if not os.environ.get('CI'):
        return None, 'disabled_non_ci'
    raw = os.environ.get('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS')
    if raw is None:
        adaptive = _adaptive_threshold(history_samples or [])
        if adaptive is not None:
            return adaptive, 'adaptive_history'
        return _DEFAULT_CI_WORKFLOW_SECONDS, 'default'
    try:
        parsed = float(raw)
    except ValueError:
        return _DEFAULT_CI_WORKFLOW_SECONDS, 'env_invalid_default'
    return max(0.0, parsed), 'env'


def _adaptive_threshold(samples: List[float]) -> Optional[float]:
    """Compute adaptive workflow threshold from history samples."""
    cleaned = [value for value in samples if value >= 0.0]
    min_samples = _read_int_env(
        'DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES',
        _MIN_ADAPTIVE_SAMPLES,
        minimum=1,
    )
    if len(cleaned) < min_samples:
        return None
    window = _read_int_env(
        'DI_EFFECT_MERMAID_ADAPTIVE_WINDOW',
        _DEFAULT_ADAPTIVE_WINDOW,
        minimum=1,
    )
    trimmed = _winsorize_samples(
        cleaned[-window:],
        trim_ratio=_read_float_env(
            'DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO',
            _DEFAULT_ADAPTIVE_TRIM_RATIO,
            minimum=0.0,
            maximum=0.45,
        ),
    )
    p95 = _percentile(trimmed, 0.95)
    p50 = _percentile(trimmed, 0.50)
    adaptive = max(_DEFAULT_CI_WORKFLOW_SECONDS, p95 * 1.35, p50 * 2.0)
    floor = _read_float_env(
        'DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS',
        _DEFAULT_CI_WORKFLOW_SECONDS,
        minimum=0.0,
    )
    ceiling = _read_float_env(
        'DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS',
        _DEFAULT_ADAPTIVE_MAX_SECONDS,
        minimum=floor,
    )
    return round(min(max(adaptive, floor), ceiling), 3)


def _percentile(values: List[float], quantile: float) -> float:
    """Return percentile value for quantile in [0, 1]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = round((len(ordered) - 1) * quantile)
    index = max(0, min(index, len(ordered) - 1))
    return float(ordered[index])


def _winsorize_samples(samples: List[float], *, trim_ratio: float) -> List[float]:
    """Winsorize samples to reduce outlier impact."""
    if not samples:
        return []
    if trim_ratio <= 0.0:
        return list(samples)
    low = _percentile(samples, trim_ratio)
    high = _percentile(samples, 1.0 - trim_ratio)
    if high < low:
        low, high = high, low
    return [min(max(value, low), high) for value in samples]


def _read_int_env(name: str, default: int, *, minimum: int = 0) -> int:
    """Read bounded integer env var with fallback."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        parsed = int(raw)
    except ValueError:
        return default
    return max(minimum, parsed)


def _read_float_env(
    name: str,
    default: float,
    *,
    minimum: float = 0.0,
    maximum: Optional[float] = None,
) -> float:
    """Read bounded float env var with fallback."""
    raw = os.environ.get(name)
    if raw is None:
        value = default
    else:
        try:
            value = float(raw)
        except ValueError:
            value = default
    value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


def _read_workflow_history(path: Path) -> List[float]:
    """Read workflow duration history samples."""
    if not path.is_file():
        return []
    try:
        payload = load_json_document(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    if isinstance(payload, list):
        return _coerce_history_samples(payload)
    if isinstance(payload, dict):
        return _coerce_history_samples(payload.get('samples', []))
    return []


def _coerce_history_samples(raw: object) -> List[float]:
    """Coerce history sample list into valid non-negative float list."""
    if not isinstance(raw, list):
        return []
    result: List[float] = []
    for item in raw:
        if isinstance(item, bool):
            continue
        if isinstance(item, (int, float)):
            value = float(item)
            if value >= 0.0:
                result.append(value)
    return result


def _write_workflow_history(path: Path, samples: List[float]) -> None:
    """Write workflow duration history samples."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'samples': samples,
        'count': len(samples),
    }
    write_json_document(
        path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
    )


def _read_workflow_seconds(report_path: Path) -> Optional[float]:
    """Read workflow_seconds from agentic pipeline report."""
    try:
        payload = load_optional_json_mapping(report_path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None
    summary = payload.get('summary')
    if not isinstance(summary, dict):
        return None
    durations = summary.get('durations')
    if not isinstance(durations, dict):
        return None
    value = durations.get('workflow_seconds')
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        parsed = float(value)
        if parsed >= 0.0:
            return parsed
    return None


def _record_workflow_history(*, history_path: Path, pipeline_report_path: Path) -> None:
    """Append latest workflow duration sample to history file."""
    sample = _read_workflow_seconds(pipeline_report_path)
    if sample is None:
        return
    samples = _read_workflow_history(history_path)
    samples.append(sample)
    limit = _read_int_env('DI_EFFECT_MERMAID_HISTORY_LIMIT', _MAX_HISTORY_SAMPLES, minimum=5)
    if len(samples) > limit:
        samples = samples[-limit:]
    _write_workflow_history(history_path, samples)


def _select_scope_paths(*, root: Path, candidates: List[Path]) -> List[str]:
    """Select markdown scope under docs/examples/README for fast gate."""
    selected: List[str] = []
    seen = set()
    for path in candidates:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if not rel.endswith('.md'):
            continue
        if not _in_fast_scope(rel):
            continue
        if rel in seen:
            continue
        seen.add(rel)
        selected.append(rel)
    return sorted(selected)


def _in_fast_scope(rel_path: str) -> bool:
    """Return whether a relative path is in fast gate scope."""
    if rel_path == _FAST_SCOPE[2]:
        return True
    return rel_path.startswith((_FAST_SCOPE[0], _FAST_SCOPE[1]))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
