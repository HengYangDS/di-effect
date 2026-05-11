"""Tests for package-owned OpenSpec command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.cli.routing.signals as routing_signals_module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _disable_reexec,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _write_live_capability,
)
from tests.unit.di_effect_tooling.repo.openspec_spec.cli.openspec_command_support import (
    _write_proposals,
)

# ============================================================================
# Tests
# ============================================================================


def test_routing_signals_main_reexecs_with_output_overrides_and_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(routing_signals_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(routing_signals_module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert (
        routing_signals_module.main(
            [
                '--output-json',
                'var/artifacts/openspec/routing.custom.json',
                '--output-markdown',
                'var/artifacts/openspec/routing.custom.md',
                '--config',
                str(config_path),
                '--config-section',
                'local',
                '--log-json',
            ]
        )
        == 17
    )
    assert calls == {
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.routing.signals',
        'argv': (
            '--output-json',
            'var/artifacts/openspec/routing.custom.json',
            '--output-markdown',
            'var/artifacts/openspec/routing.custom.md',
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_ROUTING_SIGNALS_REEXEC',
    }


def test_routing_signals_run_writes_json_and_markdown_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_live_capability(tmp_path)
    _write_proposals(tmp_path)
    monkeypatch.setattr(routing_signals_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, routing_signals_module)
    args = TestNamespace(
        output_json='var/artifacts/openspec/routing_signals.test.json',
        output_markdown='var/artifacts/openspec/routing_signals.test.md',
        config_path=None,
        config_section=None,
        log_json=False,
    )

    exit_code = routing_signals_module._run(args)  # noqa: SLF001

    json_path = tmp_path / Path(args.output_json)
    markdown_path = tmp_path / Path(args.output_markdown)
    payload = load_json_mapping_file(json_path)
    rendered = markdown_path.read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 4
    assert payload['summary']['resolved_entries'] == 2
    assert payload['summary']['families_declared'] >= 1
    assert payload['summary']['entries_without_change'] == 1
    assert payload['summary']['unresolved_routes'] == 0
    assert 'OpenSpec Routing Signals' in rendered
    assert '## Family Coverage' in rendered
    assert '## Topology Health' in rendered
    assert '## Metadata Gaps' in rendered
    assert '`openspec-validation`' in rendered
