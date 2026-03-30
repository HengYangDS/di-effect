"""Section-governance reporting and trend helpers.

Responsibility: summarize governed file results and render structured reports and atlases.
Usage: imported by the section-governance CLI and focused unit tests.
Boundary: filesystem reads/writes only for explicit atlas and baseline paths; no process execution or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.section_governance_result_models import FileResult

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_atlas',
    'compare_baseline',
    'load_trend_baseline',
    'render_section_governance_report',
    'summarize_results',
    'write_atlas',
]

# ============================================================================
# Types and Constants
# ============================================================================

REGRESSION_FIELDS = ('violating_files', 'violations')

# ============================================================================
# Public API
# ============================================================================


def summarize_results(
    results: Sequence[FileResult],
    *,
    suppressed_total: int = 0,
) -> dict:
    """Return aggregate stats for human-facing and trend reporting.

    Args:
        results (Sequence[FileResult]): Per-file evaluation results to summarize.
        suppressed_total (int): Total issues suppressed by exception rules.

    Returns:
        dict: Aggregate counters for files, violations, updates, and suppressed issues.
    """
    summary = _empty_stats()
    for result in results:
        _accumulate_stats(summary, result)
    if suppressed_total > 0:
        summary['suppressed_issues'] = suppressed_total
    return summary


def load_trend_baseline(path: Path) -> Tuple[dict, Tuple[str, ...]]:
    """Load one trend-baseline JSON payload.

    Args:
        path (Path): Baseline JSON file path to load.

    Returns:
        Tuple[dict, Tuple[str, ...]]: Parsed payload and any non-fatal load issues.
    """
    if not path.is_file():
        return {}, (f'missing trend baseline: {path.as_posix()}',)
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except OSError as exc:
        return {}, (f'unable to read trend baseline {path.as_posix()}: {exc}',)
    except Exception as exc:  # noqa: BLE001 - strict parse errors
        return {}, (f'unable to parse trend baseline {path.as_posix()}: {exc}',)
    if not isinstance(payload, dict):
        return {}, (f'trend baseline must be a JSON object: {path.as_posix()}',)
    return payload, ()


def compare_baseline(current_summary: dict, baseline_payload: dict) -> Tuple[dict, List[str]]:
    """Compare current summary with one baseline summary.

    Args:
        current_summary (dict): Current aggregate stats.
        baseline_payload (dict): Parsed baseline JSON payload.

    Returns:
        Tuple[dict, List[str]]: Comparison payload and regression messages.
    """
    baseline_summary = _summary_from_baseline(baseline_payload)
    if baseline_summary is None:
        return {}, ['trend baseline is missing summary block']

    comparisons: List[dict] = []
    regression_messages: List[str] = []
    has_regression = False
    for field in REGRESSION_FIELDS:
        current = _as_int(current_summary.get(field))
        baseline = _as_int(baseline_summary.get(field))
        delta = current - baseline
        regressed = delta > 0
        if regressed:
            has_regression = True
            regression_messages.append(
                'regression detected for "{0}": baseline={1}, current={2}'.format(
                    field,
                    baseline,
                    current,
                )
            )
        comparisons.append(
            {
                'field': field,
                'baseline': baseline,
                'current': current,
                'delta': delta,
                'regressed': regressed,
            }
        )
    return (
        {
            'has_regression': has_regression,
            'comparisons': comparisons,
            'baseline_fields': list(REGRESSION_FIELDS),
        },
        regression_messages,
    )


def build_atlas(
    *,
    config_path: Path,
    exceptions_path: Path,
    changed_only: bool,
    fallback_from_changed_only: bool,
    selected_profiles: Sequence[str],
    results: Sequence[FileResult],
    trend_baseline_path: Optional[Path],
    trend_compare: Optional[dict],
) -> dict:
    """Build one machine-readable atlas payload for governed file results.

    Args:
        config_path (Path): Active policy config path.
        exceptions_path (Path): Active exception registry path.
        changed_only (bool): Whether the run was scoped to changed files.
        fallback_from_changed_only (bool): Whether changed-only mode fell back to a wider scan.
        selected_profiles (Sequence[str]): Selected profile names from the CLI.
        results (Sequence[FileResult]): Per-file evaluation results.
        trend_baseline_path (Optional[Path]): Trend baseline path when configured.
        trend_compare (Optional[dict]): Optional trend comparison payload.

    Returns:
        dict: Machine-readable atlas payload for reports and tests.
    """
    summary = summarize_results(results)
    profile_stats: Dict[str, dict] = {}
    directory_stats: Dict[str, dict] = {}

    for result in results:
        profile_payload = profile_stats.setdefault(result.profile, _empty_stats())
        _accumulate_stats(profile_payload, result)
        directory_payload = directory_stats.setdefault(
            _top_level_bucket(result.path), _empty_stats()
        )
        _accumulate_stats(directory_payload, result)

    return {
        'meta': {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'config_path': config_path.as_posix(),
            'exceptions_path': exceptions_path.as_posix(),
            'changed_only': changed_only,
            'changed_only_diff_fallback': fallback_from_changed_only,
            'selected_profiles': list(selected_profiles),
            'trend_baseline_path': trend_baseline_path.as_posix()
            if trend_baseline_path is not None
            else None,
        },
        'summary': summary,
        'profiles': profile_stats,
        'directories': directory_stats,
        'trend': trend_compare,
        'files': [
            {
                'path': result.path,
                'profile': result.profile,
                'section_blocks': result.section_blocks,
                'updated': result.updated,
                'would_update': result.would_update,
                'suppressed_issues': result.suppressed_issues,
                'issues': list(result.issues),
            }
            for result in results
        ],
    }


def write_atlas(root: Path, atlas_out: str, payload: dict) -> None:
    """Write one atlas payload to a JSON file.

    Args:
        root (Path): Repository root used to resolve relative output paths.
        atlas_out (str): Output path token from the CLI or config.
        payload (dict): Atlas payload to serialize.
    """
    output_path = Path(atlas_out)
    if not output_path.is_absolute():
        output_path = root / output_path
    write_text(
        output_path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def render_section_governance_report(
    *,
    status: str,
    results: Sequence[FileResult],
    file_issues: Sequence[str],
    supplemental_issues: Sequence[str],
    suppressed_total: int,
    fix: bool,
    dry_run: bool,
    updated_files: Sequence[str],
    would_update_files: Sequence[str],
) -> str:
    """Render one structured section-governance report.

    Args:
        status (str): Report status token such as ``passed`` or ``failed``.
        results (Sequence[FileResult]): Per-file evaluation results.
        file_issues (Sequence[str]): Direct file-level violations.
        supplemental_issues (Sequence[str]): Extra issues from exceptions or baseline loading.
        suppressed_total (int): Number of suppressed issues.
        fix (bool): Whether the command ran in fix mode.
        dry_run (bool): Whether fix mode was executed as a dry run.
        updated_files (Sequence[str]): Files rewritten during fix mode.
        would_update_files (Sequence[str]): Files that would change in dry-run mode.

    Returns:
        str: Rendered section-governance report body.
    """
    summary = summarize_results(results, suppressed_total=suppressed_total)
    (
        exception_issues,
        baseline_issues,
        regression_issues,
        other_issues,
    ) = _split_supplemental_issues(supplemental_issues)
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', status),
                ('Files', summary['files']),
                ('Sectioned files', summary['sectioned_files']),
                ('Violating files', summary['violating_files']),
                (
                    'Issues',
                    len(file_issues)
                    + len(exception_issues)
                    + len(baseline_issues)
                    + len(regression_issues)
                    + len(other_issues),
                ),
                ('Suppressed issues', suppressed_total),
                ('Updated files', len(updated_files)),
                ('Would update files', len(would_update_files)),
            ],
        )
    ]
    change_items = _change_bullets(
        fix=fix,
        dry_run=dry_run,
        updated_files=updated_files,
        would_update_files=would_update_files,
    )
    if change_items:
        sections.append(section_payload('Changes', bullets=change_items))
    if file_issues:
        sections.append(
            section_payload(
                'Warnings' if status == 'warning' else 'Violations',
                bullets=list(file_issues),
            )
        )
    if exception_issues:
        sections.append(section_payload('Exception registry issues', bullets=exception_issues))
    if baseline_issues:
        sections.append(section_payload('Trend baseline issues', bullets=baseline_issues))
    if regression_issues:
        sections.append(section_payload('Regressions', bullets=regression_issues))
    if other_issues:
        sections.append(section_payload('Supplemental issues', bullets=other_issues))
    return render_report_payload('Section governance', sections)


# ============================================================================
# Private Helpers
# ============================================================================


def _top_level_bucket(rel_path: str) -> str:
    """Return top-level bucket key for one relative path.

    Args:
        rel_path (str): Repository-relative file path.

    Returns:
        str: Top-level directory bucket, or ``.`` for root-level files.
    """
    head, sep, _tail = rel_path.partition('/')
    return head if sep else '.'


def _empty_stats() -> dict:
    """Return one empty stats payload.

    Returns:
        dict: Zero-valued stats payload used by summary accumulators.
    """
    return {
        'files': 0,
        'sectioned_files': 0,
        'violating_files': 0,
        'violations': 0,
        'updated_files': 0,
        'would_update_files': 0,
        'suppressed_issues': 0,
    }


def _accumulate_stats(stats: dict, result: FileResult) -> None:
    """Accumulate one file result into one stats payload.

    Args:
        stats (dict): Mutable stats payload to update.
        result (FileResult): Per-file evaluation result to merge into ``stats``.
    """
    stats['files'] += 1
    if result.section_blocks > 0:
        stats['sectioned_files'] += 1
    if result.issues:
        stats['violating_files'] += 1
        stats['violations'] += len(result.issues)
    if result.updated:
        stats['updated_files'] += 1
    if result.would_update:
        stats['would_update_files'] += 1
    if result.suppressed_issues > 0:
        stats['suppressed_issues'] += result.suppressed_issues


def _summary_from_baseline(payload: dict) -> Optional[dict]:
    """Return one normalized baseline summary payload.

    Args:
        payload (dict): Parsed baseline payload.

    Returns:
        Optional[dict]: Baseline summary block when present.
    """
    summary = payload.get('summary')
    if isinstance(summary, dict):
        return summary
    nested = payload.get('section_governance')
    if isinstance(nested, dict):
        nested_summary = nested.get('summary')
        if isinstance(nested_summary, dict):
            return nested_summary
    return None


def _as_int(value: object, default: int = 0) -> int:
    """Return one integer-like value with fallback.

    Args:
        value (object): Raw value to normalize.
        default (int): Fallback integer when ``value`` is not already an ``int``.

    Returns:
        int: Normalized integer value.
    """
    if isinstance(value, int):
        return value
    return default


def _split_supplemental_issues(
    issues: Sequence[str],
) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Split supplemental issues into stable report sections.

    Args:
        issues (Sequence[str]): Supplemental issue strings collected during evaluation.

    Returns:
        Tuple[List[str], List[str], List[str], List[str]]: Exception, baseline, regression, and
            uncategorized issue buckets.
    """
    exception_issues: List[str] = []
    baseline_issues: List[str] = []
    regression_issues: List[str] = []
    other_issues: List[str] = []
    for issue in issues:
        if issue.startswith('exceptions:'):
            exception_issues.append(issue.split(':', 1)[1])
            continue
        if issue.startswith('baseline:'):
            baseline_issues.append(issue.split(':', 1)[1])
            continue
        if issue.startswith('regression:'):
            regression_issues.append(issue.split(':', 1)[1])
            continue
        other_issues.append(issue)
    return exception_issues, baseline_issues, regression_issues, other_issues


def _change_bullets(
    *,
    fix: bool,
    dry_run: bool,
    updated_files: Sequence[str],
    would_update_files: Sequence[str],
) -> List[str]:
    """Return change/action bullets for fix and dry-run flows.

    Args:
        fix (bool): Whether the command ran in fix mode.
        dry_run (bool): Whether fix mode was executed as a dry run.
        updated_files (Sequence[str]): Files rewritten during fix mode.
        would_update_files (Sequence[str]): Files that would change in dry-run mode.

    Returns:
        List[str]: Human-readable change bullets for the rendered report.
    """
    if not fix:
        return []
    if dry_run:
        if would_update_files:
            return ['would update: {0}'.format(rel) for rel in sorted(would_update_files)]
        return ['no file updates needed']
    if updated_files:
        return ['updated: {0}'.format(rel) for rel in sorted(updated_files)]
    return ['already satisfied for selected files']
