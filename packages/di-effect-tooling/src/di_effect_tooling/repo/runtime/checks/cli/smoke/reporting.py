"""CLI smoke terminal reporting helpers.

Responsibility: Render CLI smoke summaries and verbose output.
Usage: Imported by the CLI smoke control module.
Boundary: Presentation only; no command execution or cache persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.reporting.output import emit_passthrough
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.runtime.checks.cli.smoke.execution import Failure

# ============================================================================
# Public API
# ============================================================================


def emit_logs(verbose: bool, logs: List[str]) -> None:
    """Emit verbose logs when enabled."""
    if not verbose:
        return
    for message in logs:
        emit_passthrough(message)


def emit_results(failures: List[Failure], timings: List[dict]) -> int:
    """Emit CLI smoke results and return the process status."""
    if failures:
        emit_structured_check_report(
            'CLI smoke',
            failure_report_sections(failures, timings),
            level='error',
            report_type='cli_smoke',
        )
        return 1
    emit_check_success('CLI smoke', detail=_success_detail(timings))
    return 0


def render_failure_report(failures: List[Failure], timings: List[dict]) -> str:
    """Render one structured CLI smoke failure report."""
    return render_report_payload('CLI smoke', failure_report_sections(failures, timings))


def failure_report_sections(failures: List[Failure], timings: List[dict]) -> List[dict]:
    """Build structured CLI smoke failure-report sections."""
    entry_count, total_elapsed, avg_elapsed, cached_entries = _timing_stats(timings)
    workers = _worker_count(timings)
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('CLI entries', entry_count),
                ('Workers', workers),
                ('Failures', len(failures)),
                ('Cached entries', cached_entries),
                ('Cumulative probe time', f'{total_elapsed:.2f}s'),
                ('Average probe time', f'{avg_elapsed:.2f}s'),
            ],
        ),
        section_payload('Failed commands', bullets=_failure_bullets(failures)),
    ]
    timing_bullets = _timing_bullets(timings)
    if timing_bullets:
        sections.append(section_payload('Slowest commands', bullets=timing_bullets))
    sections.append(
        section_payload(
            'Hint',
            bullets=['rerun with --verbose to inspect stdout/stderr for failing commands'],
        )
    )
    return sections


# ============================================================================
# Private Helpers
# ============================================================================


def _success_detail(timings: List[dict]) -> str:
    entry_count, total_elapsed, avg_elapsed, cached_entries = _timing_stats(timings)
    detail = (
        f'checked {entry_count} CLI entry point(s); '
        f'workers={_worker_count(timings)}; '
        f'cache={cached_entries}/{entry_count}; '
        f'cumulative probe={total_elapsed:.2f}s ({avg_elapsed:.2f}s avg'
    )
    return detail + ')'


def _timing_stats(timings: List[dict]) -> Tuple[int, float, float, int]:
    entry_count = len(timings)
    total_elapsed = sum(
        sum(call['seconds'] for call in entry.get('calls', ())) for entry in timings
    )
    avg_elapsed = total_elapsed / entry_count if entry_count else 0.0
    cached_entries = sum(1 for entry in timings if entry.get('cached'))
    return entry_count, total_elapsed, avg_elapsed, cached_entries


def _worker_count(timings: List[dict]) -> int:
    for entry in timings:
        raw = entry.get('workers')
        if raw is None:
            continue
        try:
            return max(1, int(raw))
        except (TypeError, ValueError):
            continue
    return 1


def _failure_bullets(failures: List[Failure]) -> List[str]:
    bullets = []
    for command, flag, message in failures:
        lines = [f'{command} {flag}']
        if message:
            lines.append(f'  - {message}')
        bullets.append('\n'.join(lines))
    return bullets


def _timing_bullets(timings: List[dict], *, top_n: int = 10) -> List[str]:
    ranked = sorted(
        ((sum(call['seconds'] for call in entry.get('calls', ())), entry) for entry in timings),
        key=lambda item: item[0],
        reverse=True,
    )
    return [_timing_bullet(entry, elapsed) for elapsed, entry in ranked[:top_n]]


def _timing_bullet(entry: dict, elapsed: float) -> str:
    if entry.get('cached'):
        detail = 'cached'
    elif entry.get('calls'):
        detail = ', '.join(
            '{}={:.2f}s'.format(call['flag'], call['seconds']) for call in entry.get('calls', ())
        )
    else:
        detail = 'no timing data'
    return '{} ({}, total={:.2f}s)'.format(entry['command'], detail, elapsed)
