"""Tests for package-owned OpenSpec command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.repo.openspec_spec.cli.routing.profile_repair_plan as profile_repair_module
import di_effect_tooling.repo.openspec_spec.cli.routing.signals as routing_signals_module
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._json import load_json_mapping_file
from tests._openspec_command_fixtures import _disable_reexec
from tests._openspec_command_fixtures import _write_live_capability
from tests._openspec_command_fixtures import _write_proposals
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _mapping(payload: Mapping[str, object], key: str) -> Mapping[str, object]:
    raw = payload.get(key, {})
    assert isinstance(raw, dict)
    return cast('Mapping[str, object]', raw)


def _mappings(payload: Mapping[str, object], key: str) -> tuple[Mapping[str, object], ...]:
    raw = payload.get(key, ())
    assert isinstance(raw, list)
    return tuple(cast('Mapping[str, object]', item) for item in raw if isinstance(item, dict))


def _int_value(payload: Mapping[str, object], key: str) -> int:
    value = payload.get(key)
    assert isinstance(value, int)
    return value


# ============================================================================
# Tests
# ============================================================================


def test_routing_signals_main_reexecs_with_output_overrides_and_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: dict[str, object] = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(routing_signals_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: str,
        argv: Sequence[str],
        *,
        root: Path,
        reexec_env: str,
        env: Mapping[str, str] | None = None,
    ) -> int:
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
    output_json = 'var/artifacts/openspec/routing_signals.test.json'
    output_markdown = 'var/artifacts/openspec/routing_signals.test.md'
    args = RuntimeNamespace(
        output_json=output_json,
        output_markdown=output_markdown,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    exit_code = routing_signals_module._run(  # noqa: SLF001
        args,
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    json_path = tmp_path / Path(output_json)
    markdown_path = tmp_path / Path(output_markdown)
    payload = load_json_mapping_file(json_path)
    summary = _mapping(payload, 'summary')
    rendered = markdown_path.read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 4
    assert payload['generated_at'] == '2023-11-14T22:13:20Z'
    assert _int_value(summary, 'resolved_entries') == 2
    assert _int_value(summary, 'families_declared') >= 1
    assert _int_value(summary, 'entries_without_change') == 1
    assert _int_value(summary, 'unresolved_routes') == 0
    assert 'OpenSpec Routing Signals' in rendered
    assert '## Family Coverage' in rendered
    assert '## Topology Health' in rendered
    assert '## Metadata Gaps' in rendered
    assert '`openspec-validation`' in rendered


def test_profile_repair_plan_run_writes_json_and_markdown_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(profile_repair_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, profile_repair_module)
    monkeypatch.setattr(
        profile_repair_module,
        'build_routing_signal_snapshot',
        lambda root: {
            'summary': {'resolved_entries': 1},
            'facet_pressure': {
                'profile_repair_candidates': [
                    {
                        'priority': 'high-history',
                        'action': 'review_recommended_facet',
                        'target': 'capability-profile',
                        'capability': 'openspec-validation',
                        'axis': 'surface',
                        'value': 'schema',
                        'entry_count': 12,
                        'active_count': 0,
                        'archived_count': 12,
                        'proposal_paths': ['openspec/changes/archive/demo/proposal.md'],
                    }
                ]
            },
        },
    )
    output_json = 'var/artifacts/openspec/profile_repair_plan.test.json'
    output_markdown = 'var/artifacts/openspec/profile_repair_plan.test.md'
    args = RuntimeNamespace(
        output_json=output_json,
        output_markdown=output_markdown,
        max_markdown_candidates=25,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    exit_code = profile_repair_module._run(  # noqa: SLF001
        args,
        clock=FrozenClock(wall_time=1_700_000_060.0, monotonic_time=8.0),
    )

    payload = load_json_mapping_file(tmp_path / Path(output_json))
    summary = _mapping(payload, 'summary')
    candidate = _mappings(payload, 'candidates')[0]
    rendered = (tmp_path / Path(output_markdown)).read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 1
    assert payload['generated_at'] == '2023-11-14T22:14:20Z'
    assert _int_value(summary, 'total_candidates') == 1
    assert _int_value(summary, 'warning_count') == 1
    assert candidate['ssot_path'] == 'openspec/specs/openspec-validation/capability.toml'
    assert 'OpenSpec Profile Repair Plan' in rendered
    assert 'review_recommended_facet' in rendered
