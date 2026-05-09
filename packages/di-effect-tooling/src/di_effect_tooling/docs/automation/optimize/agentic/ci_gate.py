"""Fast Agentic Mermaid CI gate."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import float_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_FAST_SCOPE = ('README.md', 'docs/', 'examples/')
_DEFAULT_CI_WORKFLOW_SECONDS = 6.0
_MIN_ADAPTIVE_SAMPLES = 5
_DEFAULT_ADAPTIVE_WINDOW = 40
_DEFAULT_ADAPTIVE_TRIM_RATIO = 0.1
_DEFAULT_ADAPTIVE_MIN_SECONDS = 6.0
_DEFAULT_ADAPTIVE_MAX_SECONDS = 30.0
_MAX_HISTORY_SAMPLES = 60
_WORKFLOW_HISTORY_PATH = Path(DOCS_ARTIFACTS.diagram_design_workflow_seconds_history_json)
_PIPELINE_REPORT_PATH = Path(DOCS_ARTIFACTS.diagram_design_agentic_pipeline_report_json)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(None, help='Optional markdown files/directories to gate.')

app = typer.Typer(
    help='Run fast Agentic Mermaid gate on changed markdown files.', add_completion=False
)


@app.command(name='run')
def command(  # noqa: PLR0913
    ctx: typer.Context,
    compare_root: str = typer.Option('.', '--compare-root'),
    compare_cache: bool = typer.Option(True, '--compare-cache/--no-compare-cache'),
    max_warnings: int = typer.Option(0, '--max-warnings', min=0),
    max_workflow_seconds: Optional[float] = typer.Option(None, '--max-workflow-seconds', min=0.0),
    run_workflow: bool = typer.Option(True, '--run-workflow/--skip-workflow'),
    workflow_skip_likec4: bool = typer.Option(
        True, '--workflow-skip-likec4/--workflow-with-likec4'
    ),
    base: Optional[str] = typer.Option(None, '--base'),
    head: Optional[str] = typer.Option(None, '--head'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run fast Mermaid gate for CI workflows."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute fast Mermaid gate."""
    root = repo_root()
    history_path = _repo_path(root, _WORKFLOW_HISTORY_PATH)
    samples = _read_workflow_history(history_path)
    max_seconds, _source = _resolve_workflow_threshold(
        max_workflow_seconds=args.max_workflow_seconds,
        compare_cache=args.compare_cache,
        history_samples=samples,
    )
    scope = _resolve_scope_paths(
        root=root, explicit_paths=args.paths or [], base=args.base, head=args.head
    )
    if scope is None:
        return 1
    if not scope:
        return 0
    command_line = _build_pipeline_command(
        compare_root=_repo_path(root, Path(args.compare_root)),
        compare_cache=args.compare_cache,
        max_warnings=args.max_warnings,
        max_workflow_seconds=max_seconds,
        run_workflow=args.run_workflow,
        workflow_skip_likec4=args.workflow_skip_likec4,
        scope=scope,
    )
    code = run_labeled_command('Agentic Mermaid fast gate', command_line, cwd=root)
    if args.run_workflow and args.compare_cache:
        _record_workflow_history(
            history_path=history_path, pipeline_report_path=_repo_path(root, _PIPELINE_REPORT_PATH)
        )
    return code


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_diff_refs(
    *, base: Optional[str], head: Optional[str]
) -> Tuple[Optional[str], Optional[str]]:
    if base is None:
        base = (
            os.environ.get('CI_MERGE_REQUEST_DIFF_BASE_SHA')
            or os.environ.get('CI_COMMIT_BEFORE_SHA')
            or None
        )
    if head is None:
        head = os.environ.get('CI_COMMIT_SHA') or None
    return base, head


def _select_scope_paths(*, root: Path, candidates: Sequence[Path]) -> List[str]:
    selected: Set[str] = set()
    for candidate in candidates:
        path = candidate if candidate.is_absolute() else root / candidate
        if path.suffix.lower() != '.md' or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == 'README.md' or rel.startswith(('docs/', 'examples/')):
            selected.add(rel)
    return sorted(selected)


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
    command = [
        'di-effect',
        'docs',
        'mermaid',
        'pipeline',
        '--compare-root',
        str(compare_root),
        '--dry-run',
        '--fail-on-pending',
        '--max-warnings',
        str(max_warnings),
    ]
    if max_workflow_seconds is not None:
        command.extend(['--max-workflow-seconds', str(max_workflow_seconds)])
    command.append('--run-workflow' if run_workflow else '--skip-workflow')
    command.append('--workflow-skip-likec4' if workflow_skip_likec4 else '--workflow-with-likec4')
    command.append('--compare-cache' if compare_cache else '--no-compare-cache')
    command.extend(scope)
    return command


def _resolve_workflow_threshold(
    *, max_workflow_seconds: Optional[float], compare_cache: bool, history_samples: Sequence[float]
) -> Tuple[Optional[float], str]:
    if max_workflow_seconds is not None:
        return float(max_workflow_seconds), 'cli'
    if not compare_cache:
        return None, 'disabled_no_cache'
    if not os.environ.get('CI'):
        return None, 'disabled_non_ci'
    env_value = os.environ.get('DI_EFFECT_MERMAID_MAX_WORKFLOW_SECONDS')
    if env_value:
        try:
            return float(env_value), 'env'
        except ValueError:
            return _DEFAULT_CI_WORKFLOW_SECONDS, 'env_invalid_default'
    adaptive = _adaptive_threshold(history_samples)
    if adaptive is not None:
        return adaptive, 'adaptive_history'
    return _DEFAULT_CI_WORKFLOW_SECONDS, 'default'


def _adaptive_threshold(samples: Sequence[float]) -> Optional[float]:
    min_samples = _env_int('DI_EFFECT_MERMAID_ADAPTIVE_MIN_SAMPLES', _MIN_ADAPTIVE_SAMPLES)
    if len(samples) < min_samples:
        return None
    window = _env_int('DI_EFFECT_MERMAID_ADAPTIVE_WINDOW', _DEFAULT_ADAPTIVE_WINDOW)
    trim_ratio = _env_float('DI_EFFECT_MERMAID_ADAPTIVE_TRIM_RATIO', _DEFAULT_ADAPTIVE_TRIM_RATIO)
    min_seconds = _env_float(
        'DI_EFFECT_MERMAID_ADAPTIVE_MIN_SECONDS', _DEFAULT_ADAPTIVE_MIN_SECONDS
    )
    max_seconds = _env_float(
        'DI_EFFECT_MERMAID_ADAPTIVE_MAX_SECONDS', _DEFAULT_ADAPTIVE_MAX_SECONDS
    )
    values = sorted(float(value) for value in samples[-window:])
    trim = int(len(values) * max(0.0, min(0.45, trim_ratio)))
    if trim:
        values = values[trim:-trim] or values
    mean = sum(values) / len(values)
    threshold = max(min_seconds, mean * 1.5)
    return round(min(max_seconds, threshold), 3)


def _write_workflow_history(path: Path, samples: Sequence[float]) -> None:
    write_json_document(
        path,
        [float(item) for item in samples],
        ensure_ascii=True,
        indent=None,
        ensure_parent=True,
    )


def _read_workflow_history(path: Path) -> List[float]:
    if not path.is_file():
        return []
    try:
        payload = load_json_document(path, encoding='utf-8')
    except (OSError, ValueError):
        return []
    if not isinstance(payload, list):
        return []
    values: List[float] = []
    for item in payload:
        try:
            values.append(float_value(item))
        except (TypeError, ValueError):
            continue
    return values


def _record_workflow_history(*, history_path: Path, pipeline_report_path: Path) -> None:
    if not pipeline_report_path.is_file():
        return
    try:
        payload = load_json_mapping(pipeline_report_path, encoding='utf-8')
        summary = mapping_or_empty(payload.get('summary'))
        durations = mapping_or_empty(summary.get('durations'))
        seconds = float_value(durations.get('workflow_seconds'))
    except (OSError, KeyError, TypeError, ValueError):
        return
    limit = _env_int('DI_EFFECT_MERMAID_HISTORY_LIMIT', _MAX_HISTORY_SAMPLES)
    samples = [*_read_workflow_history(history_path), seconds][-limit:]
    _write_workflow_history(history_path, samples)


def _resolve_scope_paths(
    *, root: Path, explicit_paths: List[Path], base: Optional[str], head: Optional[str]
) -> Optional[List[str]]:
    if explicit_paths:
        docs = resolve_doc_paths(
            root,
            paths=[path if path.is_absolute() else root / path for path in explicit_paths],
            repo_root=root,
        )
        return _select_scope_paths(root=root, candidates=docs)
    resolved_base, resolved_head = _resolve_diff_refs(base=base, head=head)
    changed = git_changed_files(root, resolved_base, resolved_head)
    if changed is None:
        return None
    return _select_scope_paths(root=root, candidates=[Path(item) for item in changed])


def _repo_path(root: Path, value: Path) -> Path:
    return value if value.is_absolute() else root / value


def _env_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


def _env_float(key: str, default: float) -> float:
    try:
        return float(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
