"""Tests for checked process command helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.process.commands.results.checked as module
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_command_failure_message_prefers_trimmed_stderr() -> None:
    message = module.command_failure_message(
        'sync refs',
        TestNamespace(stdout='out', stderr=' err '),
    )

    assert message == 'Failed to sync refs: err'


def test_command_failure_detail_uses_default_when_output_is_empty() -> None:
    assert (
        module.command_failure_detail(
            TestNamespace(stdout='', stderr=''),
        )
        == 'unknown error'
    )


def test_require_command_ok_returns_successful_result() -> None:
    result = command_result()

    assert module.require_command_ok(result, 'sync refs') is result


def test_require_command_ok_raises_with_default_detail() -> None:
    with pytest.raises(RuntimeError, match='Failed to sync refs: unknown error'):
        module.require_command_ok(
            command_result(returncode=1),
            'sync refs',
        )
