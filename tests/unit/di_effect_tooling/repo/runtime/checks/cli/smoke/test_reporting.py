"""Tests for CLI smoke reporting helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.runtime.checks.cli.smoke.reporting as module

# ============================================================================
# Tests
# ============================================================================


def test_success_detail_reports_cumulative_probe_time() -> None:
    detail = module._success_detail(  # noqa: SLF001
        [
            {
                'command': 'di-effect one',
                'workers': 4,
                'calls': [{'flag': '--help', 'seconds': 2.0}],
            },
            {
                'command': 'di-effect two',
                'calls': [
                    {'flag': '--help', 'seconds': 3.0},
                    {'flag': '--version', 'seconds': 1.0},
                ],
            },
        ]
    )

    assert detail == (
        'checked 2 CLI entry point(s); workers=4; cache=0/2; cumulative probe=6.00s (3.00s avg)'
    )
