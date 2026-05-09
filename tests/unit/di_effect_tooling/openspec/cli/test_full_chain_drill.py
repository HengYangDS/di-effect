"""Tests for OpenSpec full-chain drill CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.openspec.cli.full_chain_drill as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_writes_reports_and_emits_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = {
        'schema_version': 2,
        'summary': {'status': 'pass', 'required_failures': 0},
        'artifacts': {
            'drill_json': 'var/artifacts/openspec/full_chain_drill.test.json',
            'drill_markdown': 'var/artifacts/openspec/full_chain_drill.test.md',
        },
        'activation_contract': {'ok': True, 'paths': {}},
        'spec_bridge_status': {'repo_root': tmp_path.as_posix(), 'executables': {'openspec': True}},
        'steps': [],
    }

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.drill, 'collect_drill_report', lambda root, **kwargs: payload)
    monkeypatch.setattr(
        module.drill, 'render_markdown', lambda payload: '# OpenSpec Full-Chain Drill\n'
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module.run(
        TestNamespace(
            output_json='var/artifacts/openspec/full_chain_drill.test.json',
            output_markdown='var/artifacts/openspec/full_chain_drill.test.md',
            timeout_seconds=30,
            continue_on_failure=True,
        )
    )

    rendered = (tmp_path / 'var/artifacts/openspec/full_chain_drill.test.md').read_text(
        encoding='utf-8'
    )
    saved_payload = load_json_mapping_file(
        tmp_path / 'var/artifacts/openspec/full_chain_drill.test.json'
    )

    assert code == 0
    assert saved_payload['summary']['status'] == 'pass'
    assert rendered == '# OpenSpec Full-Chain Drill\n'
    assert messages == [
        'OpenSpec full-chain drill: status=pass required_failures=0 json={} markdown={}'.format(
            tmp_path / 'var/artifacts/openspec/full_chain_drill.test.json',
            tmp_path / 'var/artifacts/openspec/full_chain_drill.test.md',
        )
    ]
