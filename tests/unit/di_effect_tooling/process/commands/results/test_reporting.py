"""Tests for process command reporting helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.commands.results.reporting as module

# ============================================================================
# Tests
# ============================================================================


def test_tail_text_returns_last_n_lines() -> None:
    payload = '\n'.join(['line-1', 'line-2', 'line-3'])
    assert module.tail_text(payload, max_lines=2) == 'line-2\nline-3'


def test_parse_json_text_returns_none_for_blank_or_invalid_text() -> None:
    assert module.parse_json_text('') is None
    assert module.parse_json_text('not-json') is None


def test_build_process_result_supports_custom_output_fields() -> None:
    payload = module.build_process_result(
        7,
        'stdout',
        'stderr',
        ok=True,
        static_fields={'label': 'demo'},
        stdout_field='stdout_tail',
        stderr_field='stderr_tail',
    )
    assert payload == {
        'label': 'demo',
        'exit_code': 7,
        'ok': True,
        'stdout_tail': 'stdout',
        'stderr_tail': 'stderr',
    }


def test_build_command_payload_includes_stdout_json_when_parseable() -> None:
    payload = module.build_command_payload(
        ['demo', '--json'],
        0,
        '{"ok": true}',
        '',
        static_fields={'label': 'demo'},
    )
    assert payload == {
        'label': 'demo',
        'command': ['demo', '--json'],
        'exit_code': 0,
        'ok': True,
        'stdout': '{"ok": true}',
        'stderr': '',
        'stdout_json': {'ok': True},
    }


def test_build_command_result_row_supports_explicit_ok_override() -> None:
    payload = module.build_command_result_row(
        ['demo'],
        1,
        'stdout-1\nstdout-2',
        'stderr-1\nstderr-2',
        ok=True,
        static_fields={'label': 'demo'},
        max_tail_lines=1,
    )
    assert payload == {
        'label': 'demo',
        'command': ['demo'],
        'exit_code': 1,
        'ok': True,
        'stdout_tail': 'stdout-2',
        'stderr_tail': 'stderr-2',
    }


def test_build_command_payload_from_mapping_strips_output_and_parses_stdout_json() -> None:
    payload = module.build_command_payload_from_mapping(
        ['demo', '--json'],
        {
            'exit_code': '0',
            'stdout': '  {"ok": true}\n',
            'stderr': '\n',
        },
        strip_output=True,
        static_fields={'label': 'demo'},
    )

    assert payload == {
        'label': 'demo',
        'command': ['demo', '--json'],
        'exit_code': 0,
        'ok': True,
        'stdout': '{"ok": true}',
        'stderr': '',
        'stdout_json': {'ok': True},
    }
