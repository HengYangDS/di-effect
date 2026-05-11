"""Report rendering helpers for pytest summary output."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

# ============================================================================
# Test Data
# ============================================================================

REPORT_OUTCOMES = ('passed', 'failed', 'skipped', 'xfailed', 'xpassed', 'error')

# ============================================================================
# Public API
# ============================================================================


def render_report_markdown(payload: Dict[str, object]) -> str:
    """Render one markdown report from summary payload data."""
    lines = ['# Test Summary', '']
    _append_summary(lines, payload)
    _append_artifacts(lines, payload.get('artifacts', {}))
    _append_outcomes(lines, payload.get('outcomes', {}))
    _append_group_table(lines, 'By Layer', payload.get('by_layer', {}), 20)
    _append_group_table(lines, 'By Component', payload.get('by_component', {}), 25)
    _append_group_table(lines, 'By Module', payload.get('by_module', {}), 30)
    _append_label_audit(lines, payload.get('label_audit', {}))
    _append_slow_tests(lines, payload.get('slow_tests', []))
    lines.append('')
    return '\n'.join(lines)


# ============================================================================
# Private Helpers
# ============================================================================


def _append_summary(lines: List[str], payload: Dict[str, object]) -> None:
    """Append summary metadata to report lines."""
    run = payload.get('run', {})
    collection = payload.get('collection', {})
    warnings_summary = payload.get('warnings', {})
    targets = run.get('targets', [])
    summary_items = [
        ('Status', payload.get('status')),
        ('Exit code', payload.get('exit_code')),
        ('Start', run.get('start')),
        ('End', run.get('end')),
        ('Duration (s)', run.get('duration_s')),
        ('Python', run.get('python')),
        ('Platform', run.get('platform')),
        ('Host', run.get('host')),
        ('CWD', run.get('cwd')),
        ('Selected', collection.get('selected')),
        ('Deselected', collection.get('deselected')),
        ('Total', collection.get('total')),
        ('Warnings', warnings_summary.get('count')),
    ]
    if isinstance(targets, list) and targets:
        summary_items.append(('Targets', ', '.join(str(item) for item in targets if item)))
    for label, value in summary_items:
        lines.append(f'- {label}: {value}')
    git = run.get('git')
    if not git:
        return
    git_items = [
        ('Git branch', git.get('branch')),
        ('Git commit', git.get('commit')),
        ('Git dirty', git.get('dirty')),
    ]
    for label, value in git_items:
        lines.append(f'- {label}: {value}')


def _append_artifacts(lines: List[str], artifacts: Dict[str, object]) -> None:
    """Append artifact paths to report lines."""
    if not artifacts:
        return
    lines.append('')
    lines.append('## Artifacts')
    artifact_items = [
        ('Allure results', artifacts.get('allure_results_dir')),
        ('Allure report', artifacts.get('allure_report_dir')),
        ('JUnit XML', artifacts.get('junit_xml')),
        ('Coverage XML', artifacts.get('coverage_xml')),
        ('Coverage JSON', artifacts.get('coverage_json')),
    ]
    for label, value in artifact_items:
        if value:
            lines.append(f'- {label}: {value}')


def _append_outcomes(lines: List[str], outcomes: Dict[str, int]) -> None:
    """Append outcome counts to report lines."""
    lines.append('')
    lines.append('## Outcomes')
    for key in REPORT_OUTCOMES:
        lines.append(f'- {key}: {outcomes.get(key, 0)}')


def _append_group_table(
    lines: List[str],
    title: str,
    groups: Dict[str, Dict[str, int]],
    limit: int,
) -> None:
    """Append one grouped outcome table to report lines."""
    if not groups:
        return
    sorted_items = sorted(
        groups.items(),
        key=lambda item: (-(sum(item[1].values())), item[0]),
    )
    trimmed = sorted_items[:limit]
    lines.append('')
    lines.append(f'## {title}')
    lines.append('| group | total | passed | failed | error | skipped | xfailed | xpassed |')
    lines.append('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for name, counts in trimmed:
        total = sum(counts.values())
        lines.append(
            f'| `{name}` | {total} | {counts.get("passed", 0)} | {counts.get("failed", 0)} | '
            f'{counts.get("error", 0)} | {counts.get("skipped", 0)} | {counts.get("xfailed", 0)} | '
            f'{counts.get("xpassed", 0)} |'
        )
    if len(sorted_items) > limit:
        lines.append(f'- Note: showing top {limit} groups by total tests.')


def _append_label_audit(lines: List[str], label_audit: Dict[str, object]) -> None:
    """Append label audit details to report lines."""
    if not label_audit:
        return
    lines.append('')
    lines.append('## Classification Audit')
    lines.append('| issue | count | samples |')
    lines.append('| --- | ---: | --- |')

    def _samples_for(key: str) -> str:
        samples = label_audit.get(key, [])
        if not samples:
            return '-'
        formatted = []
        for sample in samples:
            escaped = str(sample).replace('|', '\\|')
            formatted.append(f'`{escaped}`')
        return ', '.join(formatted)

    lines.append(f'| total tests | {label_audit.get("total", 0)} | - |')
    lines.append(
        f'| missing layer | {label_audit.get("missing_layer", 0)} | '
        f'{_samples_for("missing_layer_samples")} |'
    )
    lines.append(
        f'| missing component (unit/property) | {label_audit.get("missing_component", 0)} | '
        f'{_samples_for("missing_component_samples")} |'
    )
    lines.append(
        f'| missing module | {label_audit.get("missing_module", 0)} | '
        f'{_samples_for("missing_module_samples")} |'
    )


def _append_slow_tests(lines: List[str], slow_tests: List[Dict[str, object]]) -> None:
    """Append slow-test ranking to report lines."""
    if not slow_tests:
        return
    lines.append('')
    lines.append('## Slow Tests (Top 10)')
    lines.append('| rank | duration_s | nodeid |')
    lines.append('| ---: | ---: | --- |')
    for idx, item in enumerate(slow_tests, 1):
        nodeid = str(item.get('nodeid') or '').replace('|', '\\|')
        duration = item.get('duration_s')
        lines.append(f'| {idx} | {duration} | `{nodeid}` |')
