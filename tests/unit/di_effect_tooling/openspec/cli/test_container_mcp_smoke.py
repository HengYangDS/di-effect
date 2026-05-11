"""Tests for OpenSpec container smoke CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.openspec.cli.container_mcp_smoke as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_writes_report_and_emits_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'run_container_smoke',
        lambda root, *, service: {
            'ok': True,
            'repo_root': root.as_posix(),
            'service': service,
        },
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module.run(
        TestNamespace(
            report_json='var/artifacts/openspec/mcp_smoke.container.test.json',
            service='override-service',
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var/artifacts/openspec/mcp_smoke.container.test.json'
    )

    assert code == 0
    assert payload['service'] == 'override-service'
    assert messages == [
        'OpenSpec container MCP smoke: status=pass json={}'.format(
            tmp_path / 'var/artifacts/openspec/mcp_smoke.container.test.json'
        )
    ]
