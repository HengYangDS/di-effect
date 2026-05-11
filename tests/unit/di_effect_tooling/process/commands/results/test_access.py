"""Tests for process command result helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.commands.results.access as module
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_decode_external_text_replaces_invalid_utf8_bytes() -> None:
    payload = b'prefix\xffsuffix'

    assert module.decode_external_text(payload) == 'prefix\ufffdsuffix'


def test_decode_external_text_returns_empty_string_for_none() -> None:
    assert module.decode_external_text(None) == ''


def test_command_exit_code_coerces_returncode_values() -> None:
    assert module.command_exit_code(command_result(returncode='0')) == 0
    assert module.command_exit_code(command_result(returncode=1)) == 1


def test_command_exit_code_falls_back_to_default() -> None:
    assert module.command_exit_code(object()) == 1
    assert module.command_exit_code(command_result(returncode=None), default=7) == 7


def test_command_ok_uses_canonical_exit_code_accessor() -> None:
    assert module.command_ok(command_result()) is True
    assert module.command_ok(command_result(returncode='9')) is False


def test_command_stdout_and_stderr_decode_boundary_payloads() -> None:
    result = TestNamespace(stdout=b'out\xff', stderr='err')

    assert module.command_stdout(result) == 'out\ufffd'
    assert module.command_stderr(result) == 'err'


def test_command_output_combines_non_empty_streams_in_requested_order() -> None:
    result = TestNamespace(stdout='out', stderr='err')

    assert module.command_output(result) == 'out\nerr'
    assert module.command_output(result, separator=' | ', stderr_first=True) == 'err | out'


def test_command_detail_prefers_trimmed_stderr_then_stdout() -> None:
    assert module.command_detail(TestNamespace(stdout=' out ', stderr=' err ')) == 'err'
    assert module.command_detail(TestNamespace(stdout=' out ', stderr='   ')) == 'out'
