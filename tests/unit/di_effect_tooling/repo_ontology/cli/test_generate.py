"""Tests for the RepoOS generation CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.repo_ontology.cli.generate as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_main_writes_artifacts_when_generation_succeeds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    writes = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'maybe_reexec_module_in_host_env', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module,
        'build_repo_ontology_payload',
        lambda root: {'summary': {'surface_count': 6}},
    )
    monkeypatch.setattr(
        module,
        'build_repo_ontology_markdown',
        lambda payload, *, root, output_md: '# Repo Ontology Summary\n',
    )
    monkeypatch.setattr(
        module,
        'write_repo_ontology_artifacts',
        lambda **kwargs: writes.update(kwargs),
    )
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.main([])

    assert exit_code == 0
    assert writes['output_json'] == module.DEFAULT_OUTPUT_JSON
    assert writes['output_md'] == module.DEFAULT_OUTPUT_MD
    assert messages == [
        f'RepoOS ontology generated: json={module.DEFAULT_OUTPUT_JSON} md={module.DEFAULT_OUTPUT_MD}'
    ]


def test_main_check_mode_delegates_to_artifact_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'maybe_reexec_module_in_host_env', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module,
        'build_repo_ontology_payload',
        lambda root: {'summary': {'surface_count': 6}},
    )
    monkeypatch.setattr(
        module,
        'build_repo_ontology_markdown',
        lambda payload, *, root, output_md: '# Repo Ontology Summary\n',
    )

    def _fake_check(**kwargs: object) -> int:
        calls.update(kwargs)
        return 19

    monkeypatch.setattr(module, 'check_repo_ontology_artifacts', _fake_check)

    exit_code = module.main(['--check'])

    assert exit_code == 19
    assert calls['output_json'] == module.DEFAULT_OUTPUT_JSON
    assert calls['output_md'] == module.DEFAULT_OUTPUT_MD
    assert calls['root'] == tmp_path


def test_run_reexecs_under_canonical_host_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    args = TestNamespace(
        output=module.DEFAULT_OUTPUT_JSON,
        output_md=module.DEFAULT_OUTPUT_MD,
        check=True,
        config_path='config.toml',
        config_section='repo',
        log_json=True,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_reexec(module_name: object, argv: object, *, root: object, reexec_env: object) -> int:  # noqa: ANN001
        calls['module_name'] = module_name
        calls['argv'] = tuple(argv)
        calls['root'] = root
        calls['reexec_env'] = reexec_env
        return 17

    monkeypatch.setattr(module, 'maybe_reexec_module_in_host_env', _fake_reexec)

    assert module._run(args) == 17  # noqa: SLF001
    assert calls == {
        'module_name': 'di_effect_tooling.repo.repo_ontology.cli.generate',
        'argv': ('--check', '--config', 'config.toml', '--config-section', 'repo', '--log-json'),
        'root': tmp_path,
        'reexec_env': 'DI_EFFECT_REPO_ONTOLOGY_GENERATE_REEXEC',
    }
