#!/usr/bin/env python
"""Record quality trend metrics for lint/doc/layout checks.

Responsibility: Run mandatory quality checks and append trend data.
Usage: python -m scripts.maintenance.record_quality_trends --output <path>
Boundary: Records metrics under var/reports without mutating source files.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_head_branch
from di_effect_tooling.git.commands import git_head_sha
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_METRICS_JSON
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'quality' / 'quality-trends.jsonl'
RUFF_PATHS = [
    'packages',
    'scripts',
    'tests',
    'examples',
    'tools',
    'docs',
    'conftest.py',
    'sitecustomize.py',
]

CHECKS = [
    (
        'ruff_check',
        [sys.executable, '-m', 'ruff', 'check', *RUFF_PATHS],
    ),
    (
        'ruff_format',
        [sys.executable, '-m', 'ruff', 'format', '--check', *RUFF_PATHS],
    ),
    (
        'config_layout',
        [sys.executable, '-m', 'scripts.checks.check_config_layout'],
    ),
    (
        'doc_checks_fast',
        [sys.executable, '-m', 'scripts.run.run_doc_checks_fast'],
    ),
    (
        'doc_metrics',
        [sys.executable, '-m', 'scripts.checks.check_doc_metrics'],
    ),
]
DOC_METRICS_PATH = Path(DOCS_METRICS_JSON)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Record quality trend metrics.', add_completion=False)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSONL path for quality trends.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Record quality trend metrics."""
    args = prepare_cli_args(
        ctx,
        output=output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _run_check(name: str, command: List[str], *, root: Path) -> Dict[str, object]:
    """Run a check command and return its result metadata."""
    emit_line(f'Running {name}...')
    start = time.monotonic()
    result = run_command(command, cwd=root)
    duration_ms = int((time.monotonic() - start) * 1000)
    return {
        'ok': result.returncode == 0,
        'exit_code': result.returncode,
        'duration_ms': duration_ms,
    }


def _run_checks(root: Path) -> Dict[str, Dict[str, object]]:
    """Run all configured checks and return their results."""
    results: Dict[str, Dict[str, object]] = {}
    for name, command in CHECKS:
        results[name] = _run_check(name, command, root=root)
    return results


def _overall_ok(results: Dict[str, Dict[str, object]]) -> bool:
    """Return True when all required checks passed."""
    required = [name for name in results if name != 'doc_metrics']
    return all(results[name].get('ok', False) for name in required)


def _collect_doc_metrics(root: Path) -> Dict[str, object]:
    """Collect documentation metrics from the metrics artifact."""
    path = root / DOC_METRICS_PATH
    try:
        payload = load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}
    file_counts = payload.get('file_counts', {})
    quality = payload.get('quality_indicators', {})
    size = payload.get('size_distribution', {})
    metadata = payload.get('metadata_coverage', {})
    return {
        'total_docs': file_counts.get('total_docs'),
        'ssot_docs': file_counts.get('ssot_docs'),
        'documentation_health': quality.get('documentation_health'),
        'size_compliance_pct': quality.get('size_compliance_pct'),
        'metadata_completeness': quality.get('metadata_completeness'),
        'oversized_docs_count': quality.get('oversized_docs_count'),
        'size_average': size.get('average'),
        'size_max': size.get('max'),
        'status_coverage_pct': metadata.get('status_coverage_pct'),
        'reference_map_coverage_pct': metadata.get('reference_map_coverage_pct'),
    }


def _resolve_git_metadata(root: Path) -> Dict[str, str]:
    """Resolve git metadata for the report entry."""
    commit = os.getenv('CI_COMMIT_SHA') or git_head_sha(root) or 'unknown'
    branch = os.getenv('CI_COMMIT_BRANCH') or git_head_branch(root) or 'unknown'
    return {'commit': commit, 'branch': branch}


def _build_entry(
    *,
    root: Path,
    results: Dict[str, Dict[str, object]],
) -> Dict[str, object]:
    """Build the quality trend entry payload."""
    meta = _resolve_git_metadata(root)
    doc_metrics = _collect_doc_metrics(root)
    ok = _overall_ok(results)
    return {
        'timestamp': utc_now(),
        'commit': meta['commit'],
        'branch': meta['branch'],
        'checks': results,
        'doc_metrics': doc_metrics,
        'ok': ok,
    }


def _append_entry(output: Path, entry: Dict[str, object]) -> None:
    """Append a quality trend entry to the JSONL file."""
    output_path = ensure_output_file(output)
    append_jsonl_mapping(output_path, entry, ensure_parent=True, sort_keys=True)


def _run(args: SimpleNamespace, *, root: Path) -> int:
    """Execute the quality trend recording workflow."""
    results = _run_checks(root)
    entry = _build_entry(root=root, results=results)
    _append_entry(args.output, entry)
    emit_line(f'Quality trend entry appended: {args.output}')
    if not entry.get('ok', False):
        emit_line('Quality gates failed; see check results.', file=sys.stderr)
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
