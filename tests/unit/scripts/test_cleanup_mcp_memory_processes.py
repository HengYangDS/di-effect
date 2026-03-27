"""Tests for scripts.ops.cleanup_mcp_memory_processes."""

# ============================================================================
# Imports
# ============================================================================

from scripts.ops import cleanup_mcp_memory_processes as cleanup

# ============================================================================
# Tests
# ============================================================================


def test_is_memory_mcp_command_matches_expected_patterns():
    assert cleanup._is_memory_mcp_command('npx -y @j0hanz/memory-mcp@1.7.0')  # noqa: SLF001
    assert cleanup._is_memory_mcp_command('cmd /c mcp-server-memory')  # noqa: SLF001
    assert cleanup._is_memory_mcp_command('node ... memory-mcp/dist/index.js')  # noqa: SLF001


def test_collect_target_pids_filters_non_matching_and_self():
    processes = [
        (100, 'python -m something'),
        (101, 'npx -y @j0hanz/memory-mcp@1.7.0'),
        (102, 'cmd /c mcp-server-memory'),
        (101, 'duplicate'),
    ]
    targets = cleanup._collect_target_pids(processes, current_pid=102)  # noqa: SLF001
    assert targets == [101]


def test_list_processes_windows_uses_resolved_powershell(monkeypatch):
    captured = {}

    class _Result:
        returncode = 0
        stdout = '[]'
        stderr = ''

    def _fake_run(command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return _Result()

    monkeypatch.setattr(cleanup, '_resolve_windows_powershell', lambda: 'pwsh')  # noqa: SLF001
    monkeypatch.setattr(cleanup.subprocess, 'run', _fake_run)

    assert cleanup._list_processes_windows() == []  # noqa: SLF001
    assert captured['command'][0] == 'pwsh'


def test_main_reports_process_query_failure(monkeypatch):
    lines = []
    monkeypatch.setattr(cleanup, 'emit_line', lines.append)
    monkeypatch.setattr(
        cleanup,
        '_list_processes',
        lambda: (_ for _ in ()).throw(RuntimeError('No PowerShell host found on PATH.')),
    )

    assert cleanup.main() == 1
    assert lines == ['No PowerShell host found on PATH.']
