"""Tests for package-owned OpenSpec command-plane CLIs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.governed as artifact_paths_governed
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.inspection as artifact_paths_inspection
import di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths as artifact_paths_module
import di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles as capability_profiles_module
import di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness as change_completeness_module
import di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff as live_spec_diff_module
import di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas as spec_deltas_module
import di_effect_tooling.repo.openspec_spec.cli.checks.spec_topology as spec_topology_module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from tests._openspec_command_fixtures import _disable_reexec
from tests._toml import write_toml_text_file
from tests._tooling_output_capture import capture_emit_lines
from tests._tooling_output_capture import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_artifact_paths_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.artifact-paths')
        == artifact_paths_module.PUBLIC_COMMAND
    )
    assert artifact_paths_module.app is not None
    assert callable(artifact_paths_module.main)


def test_capability_profiles_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.capability-profiles')
        == capability_profiles_module.PUBLIC_COMMAND
    )
    assert capability_profiles_module.app is not None
    assert callable(capability_profiles_module.main)


def test_capability_profiles_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(capability_profiles_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(
        capability_profiles_module,
        'maybe_reexec_module_in_host_env',
        _fake_reexec,
    )

    assert (
        capability_profiles_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_CAPABILITY_PROFILES_REEXEC',
    }


def test_change_completeness_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.change-completeness')
        == change_completeness_module.PUBLIC_COMMAND
    )
    assert change_completeness_module.app is not None
    assert callable(change_completeness_module.main)


def test_change_completeness_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(change_completeness_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(
        change_completeness_module,
        'maybe_reexec_module_in_host_env',
        _fake_reexec,
    )

    assert (
        change_completeness_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_CHANGE_COMPLETENESS_REEXEC',
    }


def test_live_spec_diff_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.live-spec-diff')
        == live_spec_diff_module.PUBLIC_COMMAND
    )
    assert live_spec_diff_module.app is not None
    assert callable(live_spec_diff_module.main)


def test_live_spec_diff_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(live_spec_diff_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(
        live_spec_diff_module,
        'maybe_reexec_module_in_host_env',
        _fake_reexec,
    )

    assert (
        live_spec_diff_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_LIVE_SPEC_DIFF_REEXEC',
    }


def test_spec_deltas_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.spec-deltas')
        == spec_deltas_module.PUBLIC_COMMAND
    )
    assert spec_deltas_module.app is not None
    assert callable(spec_deltas_module.main)


def test_spec_topology_cli_declares_cyclopts_app_contract() -> None:
    assert (
        build_command_plane_tool_text('repo.openspec.check.spec-topology')
        == spec_topology_module.PUBLIC_COMMAND
    )
    assert spec_topology_module.app is not None
    assert callable(spec_topology_module.main)


def test_spec_deltas_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(spec_deltas_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(
        spec_deltas_module,
        'maybe_reexec_module_in_host_env',
        _fake_reexec,
    )

    assert (
        spec_deltas_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_SPEC_DELTAS_REEXEC',
    }


def test_spec_topology_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(spec_topology_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(
        spec_topology_module,
        'maybe_reexec_module_in_host_env',
        _fake_reexec,
    )

    assert (
        spec_topology_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.spec_topology',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_SPEC_TOPOLOGY_REEXEC',
    }


def test_spec_topology_main_fails_for_duplicate_live_spec_headings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    spec_path = tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Demo\nThe system MUST do x.\n\n'
        '#### Scenario: Repeat\n- GIVEN x\n'
        '#### Scenario: Repeat\n- GIVEN y\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(spec_topology_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, spec_topology_module)

    assert spec_topology_module.main([]) == 1


def test_spec_topology_main_passes_for_unique_live_spec_headings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    spec_path = tmp_path / 'openspec' / 'specs' / 'demo' / 'spec.md'
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Demo\nThe system MUST do x.\n\n'
        '#### Scenario: Unique\n- GIVEN x\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(spec_topology_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, spec_topology_module)

    assert spec_topology_module.main([]) == 0


def test_artifact_paths_main_reexecs_with_forwarded_runtime_options(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    config_path = tmp_path / 'repo.toml'
    write_toml_text_file(config_path, '[local]\n')

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(
        module_name: object, argv: object, *, root: object, reexec_env: object, env: object = None
    ) -> int:  # noqa: ANN001
        del env
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(artifact_paths_module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert (
        artifact_paths_module.main(
            [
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
        'module_name': 'di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths',
        'argv': (
            '--config',
            str(config_path),
            '--config-section',
            'local',
            '--log-json',
        ),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_OPENSPEC_ARTIFACT_PATHS_REEXEC',
    }


def test_artifact_paths_collect_issues_reports_noncanonical_markers(tmp_path: Path) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'retired-one artifacts/spec_toolchain_probe.live.json\nretired-two var/artifacts/specs/spec_toolchain_probe.live.json'
        '\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 2
    assert 'artifacts/spec_toolchain_probe.live.json' in issues[0]
    assert 'var/artifacts/specs/spec_toolchain_probe' in issues[1]


def test_artifact_paths_main_passes_for_canonical_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'di-effect repo openspec check toolchain-probe --report-json '
        'var/artifacts/openspec/spec_toolchain_probe.live.json\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    assert artifact_paths_module.main([]) == 0


def test_artifact_paths_main_fails_for_noncanonical_marker_in_ci_surface(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ci_doc = tmp_path / '.config' / 'ci' / 'README.md'
    ci_doc.parent.mkdir(parents=True, exist_ok=True)
    ci_doc.write_text(
        'evidence: artifacts/spec_toolchain_probe.live.json\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    assert artifact_paths_module.main([]) == 1


def test_artifact_paths_collect_issues_reports_noncanonical_active_path_outside_archive(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'noncanonical path openspec/changes/active/demo/proposal.md\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/changes/active/' in issues[0]


def test_artifact_paths_collect_issues_reports_noncanonical_active_path_without_trailing_slash(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'noncanonical path `openspec/changes/active` should not appear in active docs\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/changes/active/' in issues[0]


def test_artifact_paths_collect_issues_reports_noncanonical_active_path_inside_archive(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'planning' / 'archive' / 'history.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/specs/active/0001-open-spec-process.md\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/specs/active/' in issues[0]


def test_artifact_paths_collect_issues_reports_monthly_archive_bucket_outside_archive(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'noncanonical path `openspec/changes/archive/2026-03/` should be canonicalized\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/changes/archive/YYYY-MM/' in issues[0]


def test_artifact_paths_collect_issues_reports_monthly_archive_bucket_inside_archive(
    tmp_path: Path,
) -> None:
    doc_path = tmp_path / 'docs' / 'planning' / 'archive' / 'history.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/changes/archive/2026-03/\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/changes/archive/YYYY-MM/' in issues[0]


def test_artifact_paths_collect_issues_reports_retired_decision_path(tmp_path: Path) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/decisions/active/0001-open-spec-governance.md\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/decisions/active/' in issues[0]


def test_artifact_paths_collect_issues_reports_spec_archive_path(tmp_path: Path) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(
        'historical path openspec/specs/archive/demo/spec.md\n',
        encoding='utf-8',
    )

    issues = artifact_paths_inspection.collect_issues(tmp_path, [doc_path])
    assert len(issues) == 1
    assert 'openspec/specs/archive/' in issues[0]


def test_collect_governed_paths_includes_docs_markdown(tmp_path: Path) -> None:
    readme_path = tmp_path / 'docs' / 'README.md'
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text('canonical path\n', encoding='utf-8')

    paths = artifact_paths_governed.collect_governed_paths(tmp_path)
    assert readme_path in paths


def test_artifact_paths_main_fails_for_bucketed_archive_subdirectory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    proposal_path = (
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / 'demo' / 'proposal.md'
    )
    proposal_path.parent.mkdir(parents=True, exist_ok=True)
    proposal_path.write_text('# Demo\n', encoding='utf-8')

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    assert artifact_paths_module.main([]) == 1


def test_artifact_paths_main_fails_for_flat_bucket_redirect_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    redirect_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    redirect_path.parent.mkdir(parents=True, exist_ok=True)
    redirect_path.write_text('# Historical Archive Redirect\n', encoding='utf-8')

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    assert artifact_paths_module.main([]) == 1


def test_artifact_paths_main_emits_failure_report_for_retired_artifact_markers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = []

    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    monkeypatch.setattr(artifact_paths_governed, 'collect_governed_paths', lambda _root: [])
    monkeypatch.setattr(
        artifact_paths_inspection,
        'collect_issues',
        lambda _root, _paths: [
            "docs/contract.md:3 contains noncanonical marker 'artifacts/spec_toolchain_probe.live.json'"
        ],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = artifact_paths_module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'OpenSpec artifact path contract',
        issues=[
            "docs/contract.md:3 contains noncanonical marker 'artifacts/spec_toolchain_probe.live.json'"
        ],
        hint=f'use {artifact_paths_module.OPENSPEC_ARTIFACTS.toolchain_probe.prefix}.<name>.json and canonical openspec change/spec/decision paths',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'OpenSpec artifact path contract'
    assert kwargs['report_sections'][0]['title'] == 'Summary'
    assert kwargs['report_sections'][1]['title'] == 'Issues'


def test_artifact_paths_main_emits_success_for_canonical_artifact_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)
    monkeypatch.setattr(artifact_paths_governed, 'collect_governed_paths', lambda _root: [])
    monkeypatch.setattr(artifact_paths_inspection, 'collect_issues', lambda _root, _paths: [])
    messages = capture_emit_lines(monkeypatch, reporting_module)

    exit_code = artifact_paths_module.main([])

    assert exit_code == 0
    assert messages == ['OpenSpec artifact path contract passed.']


def test_artifact_paths_main_skips_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()
    calls = []

    monkeypatch.setenv(artifact_paths_module.CACHE_ENV, '1')
    monkeypatch.setattr(artifact_paths_module, 'repo_root', lambda: tmp_path)
    _disable_reexec(monkeypatch, artifact_paths_module)

    def _cache_hit(**kwargs: object) -> int:
        calls.append(kwargs)
        emit('{} skipped: cache hit.'.format(kwargs['title']))
        return 0

    monkeypatch.setattr(artifact_paths_module, 'run_fingerprint_issue_check', _cache_hit)
    monkeypatch.setattr(
        artifact_paths_inspection,
        'collect_issues',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_issues should not run on cache hit')
        ),
    )

    assert artifact_paths_module.main([]) == 0
    assert len(calls) == 1
    assert calls[0]['cache_env'] == artifact_paths_module.CACHE_ENV
    assert messages == ['OpenSpec artifact path contract skipped: cache hit.']
