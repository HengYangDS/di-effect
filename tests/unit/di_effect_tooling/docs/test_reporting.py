"""Tests for docs-owned reporting helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.docs.reporting as module

# ============================================================================
# Tests
# ============================================================================


def test_build_docs_command_result_row_shapes_tailed_output() -> None:
    payload = module.build_docs_command_result_row(
        ['python', '-m', 'demo'],
        1,
        'line-1\nline-2\nline-3\n',
        'stderr\n',
        static_fields={'label': 'demo'},
        max_tail_lines=2,
    )

    assert payload == {
        'label': 'demo',
        'command': ['python', '-m', 'demo'],
        'exit_code': 1,
        'ok': False,
        'stdout_tail': 'line-2\nline-3',
        'stderr_tail': 'stderr',
    }


def test_build_docs_report_payload_preserves_static_fields() -> None:
    payload = module.build_docs_report_payload(
        {},
        static_fields={'summary': {'status': 'pass', 'checks': 1}},
    )

    assert isinstance(payload['generated_at'], str)
    assert payload['summary'] == {'status': 'pass', 'checks': 1}
