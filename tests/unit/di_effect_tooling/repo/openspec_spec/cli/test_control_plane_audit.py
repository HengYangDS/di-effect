"""Tests for OpenSpec SDD control-plane audit evidence."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.cli.control_plane_audit as control_plane_audit_module
from di_effect_tooling.repo.openspec_spec.control_plane_audit.report import (
    build_control_plane_audit_payload,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.report import (
    render_control_plane_audit_markdown,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_minimal_openspec_control_plane(root: Path) -> None:
    spec_root = root / 'openspec' / 'specs' / 'openspec-validation'
    spec_root.mkdir(parents=True)
    (spec_root / 'spec.md').write_text('# Openspec Validation Specification\n', encoding='utf-8')
    write_toml_text_file(spec_root / 'capability.toml', 'family = "spec-governance"\n')
    changes_root = root / 'openspec' / 'changes'
    (changes_root / 'demo').mkdir(parents=True)
    (changes_root / 'archive' / '2026-06-06-demo').mkdir(parents=True)
    (root / 'openspec' / 'specs' / 'README.md').write_text('# Specs\n', encoding='utf-8')
    facet_policy = root / '.config' / 'tooling' / 'repo' / 'openspec_dynamic_facets.toml'
    facet_policy.parent.mkdir(parents=True)
    write_toml_text_file(facet_policy, '[facets]\n')


def _disable_reexec(monkeypatch: pytest.MonkeyPatch, module: object) -> None:  # noqa: ANN001
    monkeypatch.setattr(
        module,
        'maybe_reexec_module_in_host_env',
        lambda module_name, argv, *, root, reexec_env, env=None: None,
    )


def _classes(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('boundary_classes', ())
    assert isinstance(raw, list)
    return tuple(item for item in raw if isinstance(item, dict))


def _rows(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('rows', ())
    assert isinstance(raw, list)
    return tuple(item for item in raw if isinstance(item, dict))


# ============================================================================
# Tests
# ============================================================================


def test_control_plane_audit_cli_declares_command_plane_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.control-plane-audit')
        == 'di-effect repo openspec control-plane-audit'
    )
    assert control_plane_audit_module.app is not None
    assert callable(control_plane_audit_module.main)


def test_control_plane_audit_payload_groups_traceable_read_only_rows(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)

    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    rows = _rows(payload)
    boundary_classes = {
        str(boundary_class['id']): boundary_class for boundary_class in _classes(payload)
    }
    assert payload['schema_version'] == 2
    assert payload['generated_at'] == '2026-06-06T00:00:00Z'
    assert payload['summary']['boundary_class_count'] == 4
    assert payload['summary']['row_count'] == len(rows)
    assert payload['summary']['gap_count'] == 0
    assert payload['summary']['review_count'] == 4
    assert set(boundary_classes) == {
        'mutable_truth',
        'derived_projection',
        'validation_gate',
        'residual_review_signal',
    }
    assert all(row['audit_mutation_allowed'] is False for row in rows)
    assert all(row.get('coverage_status') in {'covered', 'review'} for row in rows)
    assert all(row.get('path') or row.get('command') for row in rows)
    assert any(row['id'] == 'sdd-control-plane-audit-report' for row in rows)
    assert any(
        row.get('review_classification') == 'residual_signal'
        for row in boundary_classes['residual_review_signal']['rows']
    )


def test_control_plane_audit_markdown_renders_boundary_sections(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    rendered = render_control_plane_audit_markdown(payload)

    assert 'OpenSpec SDD Control Plane Audit' in rendered
    assert '## Mutable Truth' in rendered
    assert '## Derived Projection' in rendered
    assert '## Validation Gate' in rendered
    assert '## Residual Review Signal' in rendered
    assert '| Covered rows |' in rendered
    assert '| Gap rows | 0 |' in rendered
    assert 'di-effect repo openspec control-plane-audit' in rendered


def test_control_plane_audit_payload_reports_required_surface_gaps(tmp_path: Path) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    (tmp_path / '.config' / 'tooling' / 'repo' / 'openspec_dynamic_facets.toml').unlink()

    payload = build_control_plane_audit_payload(tmp_path, generated_at='2026-06-06T00:00:00Z')

    rows_by_id = {str(row['id']): row for row in _rows(payload)}
    facet_policy = rows_by_id['dynamic-facet-policy']
    assert facet_policy['coverage_status'] == 'gap'
    assert facet_policy['observed_count'] == 0
    assert facet_policy['required_count'] == 1
    assert payload['summary']['gap_count'] == 1
    assert payload['summary']['review_count'] == 4


def test_control_plane_audit_main_reexecs_with_output_overrides_and_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(control_plane_audit_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(control_plane_audit_module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert (
        control_plane_audit_module.main(
            [
                '--output-json',
                'var/artifacts/openspec/control_plane_audit.custom.json',
                '--output-markdown',
                'var/artifacts/openspec/control_plane_audit.custom.md',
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.control_plane_audit',
        'argv': (
            '--output-json',
            'var/artifacts/openspec/control_plane_audit.custom.json',
            '--output-markdown',
            'var/artifacts/openspec/control_plane_audit.custom.md',
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_CONTROL_PLANE_AUDIT_REEXEC',
    }


def test_control_plane_audit_run_writes_json_and_markdown_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_minimal_openspec_control_plane(tmp_path)
    monkeypatch.setattr(control_plane_audit_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, control_plane_audit_module)
    args = TestNamespace(
        output_json='var/artifacts/openspec/control_plane_audit.test.json',
        output_markdown='var/artifacts/openspec/control_plane_audit.test.md',
        config_path=None,
        config_section=None,
        log_json=False,
    )

    exit_code = control_plane_audit_module._run(args)  # noqa: SLF001

    payload = load_json_mapping_file(tmp_path / Path(args.output_json))
    rendered = (tmp_path / Path(args.output_markdown)).read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['schema_version'] == 2
    assert payload['summary']['boundary_class_count'] == 4
    assert payload['summary']['mutable_truth'] == 5
    assert payload['summary']['gap_count'] == 0
    assert payload['summary']['review_count'] == 4
    assert all(row['audit_mutation_allowed'] is False for row in _rows(payload))
    assert all(row.get('coverage_status') in {'covered', 'review'} for row in _rows(payload))
    assert 'OpenSpec SDD Control Plane Audit' in rendered
    assert '| Review rows | 4 |' in rendered
    assert 'di-effect repo openspec check change-completeness' in rendered
