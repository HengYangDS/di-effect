"""Tests for scripts.maintenance.capture_runtime_process_inventory."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import capture_runtime_process_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_parse_services_deduplicates_and_strips():
    services = module._parse_services(' runtime, gate-ci,gate-ci , gate-docs ')  # noqa: SLF001
    assert services == ['runtime', 'gate-ci', 'gate-docs']


def test_parse_ps_output_parses_pid_rows():
    rows = module._parse_ps_output(  # noqa: SLF001
        'PID PPID COMMAND COMMAND\n'
        '1 0 python python -m app\n'
        '7 1 sh sh -lc run\n',
        max_rows=10,
    )
    assert len(rows) == 2
    assert rows[0]['pid'] == 1
    assert rows[0]['ppid'] == 0
    assert rows[0]['command'] == 'python'
    assert rows[1]['argv'] == 'sh -lc run'
