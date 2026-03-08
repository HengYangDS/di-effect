"""Reporting and trend helpers for section governance checks."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Config
# ============================================================================

REGRESSION_FIELDS = ('violating_files', 'violations')

# ============================================================================
# Helpers
# ============================================================================


def _top_level_bucket(rel_path: str) -> str:
    """Return top-level bucket key for relative path."""
    head, sep, _tail = rel_path.partition('/')
    return head if sep else '.'


def _empty_stats() -> dict:
    """Return an empty stats payload."""
    return {
        'files': 0,
        'sectioned_files': 0,
        'violating_files': 0,
        'violations': 0,
        'updated_files': 0,
        'would_update_files': 0,
        'suppressed_issues': 0,
    }


def _accumulate_stats(stats: dict, result: Any) -> None:
    """Accumulate one file result into stats."""
    stats['files'] += 1
    if int(getattr(result, 'section_blocks', 0)) > 0:
        stats['sectioned_files'] += 1
    issues = getattr(result, 'issues', ())
    if issues:
        stats['violating_files'] += 1
        stats['violations'] += len(issues)
    if bool(getattr(result, 'updated', False)):
        stats['updated_files'] += 1
    if bool(getattr(result, 'would_update', False)):
        stats['would_update_files'] += 1
    suppressed_issues = int(getattr(result, 'suppressed_issues', 0) or 0)
    if suppressed_issues > 0:
        stats['suppressed_issues'] += suppressed_issues


def _load_trend_baseline(path: Path) -> Tuple[dict, Tuple[str, ...]]:
    """Load trend baseline JSON payload."""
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


def _summary_from_baseline(payload: dict) -> Optional[dict]:
    """Return normalized baseline summary payload."""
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
    """Return integer-like value with fallback."""
    if isinstance(value, int):
        return value
    return default


def _compare_baseline(current_summary: dict, baseline_payload: dict) -> Tuple[dict, List[str]]:
    """Compare current summary with baseline summary."""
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


def _build_atlas(
    *,
    config_path: Path,
    exceptions_path: Path,
    changed_only: bool,
    fallback_from_changed_only: bool,
    selected_profiles: Sequence[str],
    results: Sequence[Any],
    trend_baseline_path: Optional[Path],
    trend_compare: Optional[dict],
) -> dict:
    """Build atlas payload for machine-readable governance reporting."""
    summary = _empty_stats()
    profile_stats: Dict[str, dict] = {}
    directory_stats: Dict[str, dict] = {}

    for result in results:
        _accumulate_stats(summary, result)
        profile_payload = profile_stats.setdefault(
            str(getattr(result, 'profile', '')), _empty_stats()
        )
        _accumulate_stats(profile_payload, result)
        directory_payload = directory_stats.setdefault(
            _top_level_bucket(str(getattr(result, 'path', ''))), _empty_stats()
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
                'path': str(getattr(result, 'path', '')),
                'profile': str(getattr(result, 'profile', '')),
                'section_blocks': int(getattr(result, 'section_blocks', 0)),
                'updated': bool(getattr(result, 'updated', False)),
                'would_update': bool(getattr(result, 'would_update', False)),
                'suppressed_issues': int(getattr(result, 'suppressed_issues', 0) or 0),
                'issues': list(getattr(result, 'issues', ())),
            }
            for result in results
        ],
    }


def _write_atlas(root: Path, atlas_out: str, payload: dict) -> None:
    """Write atlas payload to JSON file."""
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
