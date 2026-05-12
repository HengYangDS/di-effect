"""Tests for process command execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.commands.execution.run as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_run_command_forwards_text_input_and_capture_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _fake_run(argv: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['argv'] = argv
        captured['kwargs'] = kwargs
        return command_result(stdout='ok')

    monkeypatch.setattr(module.subprocess, 'run', _fake_run)

    result = module.run_command(
        ['python', '-V'],
        cwd=tmp_path,
        capture_output=True,
        encoding='utf-8',
        input='payload',
    )

    assert result.returncode == 0
    assert captured['argv'] == ['python', '-V']
    assert captured['kwargs']['cwd'] == str(tmp_path)
    assert captured['kwargs']['stdout'] is module.subprocess.PIPE
    assert captured['kwargs']['stderr'] is module.subprocess.PIPE
    assert captured['kwargs']['universal_newlines'] is True
    assert captured['kwargs']['input'] == 'payload'
    assert 'stdin' not in captured['kwargs']


def test_run_command_supports_binary_input_when_text_disabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _fake_run(argv: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['argv'] = argv
        captured['kwargs'] = kwargs
        return command_result(stdout=b'', stderr=b'')

    monkeypatch.setattr(module.subprocess, 'run', _fake_run)

    result = module.run_command(
        ['git', 'apply', '-'],
        cwd=tmp_path,
        capture_output=True,
        input=b'patch-bytes',
        text=False,
    )

    assert result.returncode == 0
    assert captured['argv'] == ['git', 'apply', '-']
    assert captured['kwargs']['cwd'] == str(tmp_path)
    assert captured['kwargs']['stdout'] is module.subprocess.PIPE
    assert captured['kwargs']['stderr'] is module.subprocess.PIPE
    assert captured['kwargs']['universal_newlines'] is False
    assert captured['kwargs']['input'] == b'patch-bytes'
    assert 'stdin' not in captured['kwargs']


def test_run_command_prefers_repo_local_di_effect_wrapper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    wrapper = tmp_path / 'di-effect'
    wrapper.write_text('#!/bin/sh\n', encoding='utf-8')
    wrapper.chmod(0o755)

    def _fake_run(argv: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['argv'] = argv
        captured['kwargs'] = kwargs
        return command_result()

    monkeypatch.setattr(module.subprocess, 'run', _fake_run)

    result = module.run_command(['di-effect', 'docs', 'inventory', 'check'], cwd=tmp_path)

    assert result.returncode == 0
    assert captured['argv'] == [str(wrapper), 'docs', 'inventory', 'check']


def test_start_text_command_uses_line_buffered_text_stream(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    class _Process:
        stdout = 'stream'

    def _fake_popen(argv: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['argv'] = argv
        captured['kwargs'] = kwargs
        return _Process()

    monkeypatch.setattr(module.subprocess, 'Popen', _fake_popen)

    started = module.start_text_command(
        ['python', '-V'],
        cwd=tmp_path,
        env={'DEMO': '1'},
        errors='replace',
    )

    assert started.proc.stdout == 'stream'
    assert started.stdout == 'stream'
    assert captured['argv'] == ['python', '-V']
    assert captured['kwargs']['cwd'] == str(tmp_path)
    assert captured['kwargs']['env'] == {'DEMO': '1'}
    assert captured['kwargs']['stdout'] is module.subprocess.PIPE
    assert captured['kwargs']['stderr'] is module.subprocess.STDOUT
    assert captured['kwargs']['universal_newlines'] is True
    assert captured['kwargs']['encoding'] == 'utf-8'
    assert captured['kwargs']['errors'] == 'replace'
    assert captured['kwargs']['bufsize'] == 1


def test_start_text_command_prefers_repo_local_di_effect_wrapper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    wrapper = tmp_path / 'di-effect'
    wrapper.write_text('#!/bin/sh\n', encoding='utf-8')
    wrapper.chmod(0o755)

    class _Process:
        stdout = 'stream'

    def _fake_popen(argv: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['argv'] = argv
        captured['kwargs'] = kwargs
        return _Process()

    monkeypatch.setattr(module.subprocess, 'Popen', _fake_popen)

    started = module.start_text_command(['di-effect', 'docs', 'inventory', 'check'], cwd=tmp_path)

    assert started.stdout == 'stream'
    assert captured['argv'] == [str(wrapper), 'docs', 'inventory', 'check']


@pytest.mark.parametrize(
    ('kwargs', 'message'),
    [
        ({'capture_output': True, 'stdout': object()}, 'capture_output cannot be used'),
        ({'input': 'payload', 'stdin': object()}, 'input cannot be used with stdin'),
        ({'text': False, 'encoding': 'utf-8'}, 'encoding/errors require text=True'),
    ],
)
def test_run_command_rejects_invalid_argument_combinations(
    kwargs: dict,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        module.run_command(['python', '-V'], **kwargs)
