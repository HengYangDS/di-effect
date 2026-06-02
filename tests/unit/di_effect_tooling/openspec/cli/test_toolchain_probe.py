"""Tests for OpenSpec toolchain probe CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.openspec.cli.toolchain_probe as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_writes_report_and_emits_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.probe,
        'collect_probe_report',
        lambda root, *, continue_on_failure, command_timeout_seconds: {
            'schema_version': 2,
            'summary': {
                'status': 'pass',
                'required_failures': 0,
                'optional_failures': 1,
            },
            'steps': [],
            'diagnostics': {'repo_root': root.as_posix()},
            'next_actions': ['keep-baseline'],
        },
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module.run(
        TestNamespace(
            continue_on_failure=True,
            report_json='var/artifacts/openspec/spec_toolchain_probe.test.json',
            command_timeout_seconds=5,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var/artifacts/openspec/spec_toolchain_probe.test.json'
    )

    assert code == 0
    assert payload['summary']['status'] == 'pass'
    assert messages == [
        'Spec toolchain probe: status=pass required_failures=0 optional_failures=1 report={}'.format(
            tmp_path / 'var/artifacts/openspec/spec_toolchain_probe.test.json'
        )
    ]


def test_main_parses_cyclopts_flags_and_writes_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def collect_probe_report(
        root: Path,
        *,
        continue_on_failure: bool,
        command_timeout_seconds: int,
    ) -> dict[str, object]:
        captured['root'] = root
        captured['continue_on_failure'] = continue_on_failure
        captured['command_timeout_seconds'] = command_timeout_seconds
        return {
            'schema_version': 2,
            'summary': {
                'status': 'pass',
                'required_failures': 0,
                'optional_failures': 0,
            },
            'steps': [],
            'diagnostics': {},
            'next_actions': [],
        }

    monkeypatch.setattr(module.probe, 'collect_probe_report', collect_probe_report)

    code = module.main(
        [
            '--fail-fast',
            '--report-json',
            'var/artifacts/openspec/spec_toolchain_probe.cyclopts.json',
            '--command-timeout-seconds',
            '7',
        ]
    )

    payload = load_json_mapping_file(
        tmp_path / 'var/artifacts/openspec/spec_toolchain_probe.cyclopts.json'
    )

    assert code == 0
    assert captured == {
        'root': tmp_path,
        'continue_on_failure': False,
        'command_timeout_seconds': 7,
    }
    assert payload['summary']['status'] == 'pass'
