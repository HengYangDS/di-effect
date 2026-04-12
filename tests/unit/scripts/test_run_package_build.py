"""Tests for scripts.run.run_package_build."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.run import run_package_build as module
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _package_record(root: Path, directory_name: str, package_name: str) -> PackageRecord:
    """Create one tracked package record backed by a minimal package directory."""
    package_dir = root / 'packages' / directory_name
    package_dir.mkdir(parents=True, exist_ok=True)
    pyproject_path = package_dir / 'pyproject.toml'
    write_toml_mapping_text_file(
        pyproject_path, '[project]\nname = "{0}"\nversion = "0.3.0"\n'.format(package_name)
    )
    project = {'name': package_name, 'version': '0.3.0'}
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=pyproject_path,
        project=project,
        data={'project': project},
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_command_includes_targets_and_optional_no_isolation(tmp_path: Path) -> None:
    command = module._build_command(  # noqa: SLF001
        tmp_path / 'packages' / 'di-effect-core',
        tmp_path / 'var' / 'artifacts' / 'packages' / 'di-effect-core',
        sdist=True,
        wheel=False,
        no_isolation=True,
    )

    assert command[1:3] == ['-m', 'build']
    assert '--outdir' in command
    assert '--sdist' in command
    assert '--wheel' not in command
    assert '--no-isolation' in command


def test_run_builds_selected_packages_and_writes_manifest(monkeypatch, tmp_path: Path) -> None:
    package = _package_record(tmp_path, 'di-effect-core', 'di-effect-core')
    messages = []

    def _fake_run(command, *, cwd, capture_output):
        assert cwd == tmp_path
        assert capture_output is True
        output_dir = Path(command[command.index('--outdir') + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / 'di_effect_core-0.3.0-py3-none-any.whl').write_text('', encoding='utf-8')
        (output_dir / 'di_effect_core-0.3.0.tar.gz').write_text('', encoding='utf-8')
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise_cli_error',
        lambda *, root, message_prefix=None, hint=None: [package],  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(
        module,
        'resolve_package_records_or_raise_cli_error',
        lambda packages, selections, **kwargs: packages,  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(module, 'run_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            package=['di-effect-core'],
            out_dir='var/artifacts/packages',
            clean=True,
            sdist=True,
            wheel=True,
            no_isolation=False,
        )
    )

    manifest_path = tmp_path / 'var' / 'artifacts' / 'packages' / 'build_manifest.json'
    payload = load_json_mapping_file(manifest_path)

    assert exit_code == 0
    assert payload == {
        'artifact_root': 'var/artifacts/packages',
        'packages': [
            {
                'artifact_dir': 'var/artifacts/packages/di-effect-core',
                'artifacts': [
                    'var/artifacts/packages/di-effect-core/di_effect_core-0.3.0-py3-none-any.whl',
                    'var/artifacts/packages/di-effect-core/di_effect_core-0.3.0.tar.gz',
                ],
                'package_dir': 'packages/di-effect-core',
                'package_name': 'di-effect-core',
            }
        ],
    }
    assert messages == [
        'Built di-effect-core: 2 artifact(s) -> var/artifacts/packages/di-effect-core',
        'Wrote var/artifacts/packages/build_manifest.json',
    ]


def test_run_cleans_existing_package_artifacts_before_build(monkeypatch, tmp_path: Path) -> None:
    package = _package_record(tmp_path, 'di-effect-core', 'di-effect-core')
    stale_path = tmp_path / 'var' / 'artifacts' / 'packages' / 'di-effect-core' / 'stale.txt'
    stale_path.parent.mkdir(parents=True, exist_ok=True)
    stale_path.write_text('stale', encoding='utf-8')

    def _fake_run(command, *, cwd, capture_output):
        _ = cwd, capture_output
        output_dir = Path(command[command.index('--outdir') + 1])
        (output_dir / 'di_effect_core-0.3.0-py3-none-any.whl').write_text('', encoding='utf-8')
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise_cli_error',
        lambda *, root, message_prefix=None, hint=None: [package],  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(
        module,
        'resolve_package_records_or_raise_cli_error',
        lambda packages, selections, **kwargs: packages,  # noqa: ARG005,SLF001
    )
    monkeypatch.setattr(module, 'run_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', lambda _message: None)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            package=['di-effect-core'],
            out_dir='var/artifacts/packages',
            clean=True,
            sdist=False,
            wheel=True,
            no_isolation=False,
        )
    )

    assert exit_code == 0
    assert stale_path.exists() is False


def test_run_requires_at_least_one_build_target() -> None:
    with pytest.raises(module.CLIError, match='select at least one package build target'):
        module._run(  # noqa: SLF001
            SimpleNamespace(
                package=[],
                out_dir='var/artifacts/packages',
                clean=True,
                sdist=False,
                wheel=False,
                no_isolation=False,
            )
        )


def test_run_raises_cli_error_when_package_metadata_load_fails(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_package_records_or_raise_cli_error',
        lambda *, root, message_prefix=None, hint=None: (_ for _ in ()).throw(  # noqa: ARG005,SLF001
            module.CLIError('package metadata load failed: invalid package metadata', exit_code=2)
        ),
    )

    with pytest.raises(
        module.CLIError, match='package metadata load failed: invalid package metadata'
    ):
        module._run(  # noqa: SLF001
            SimpleNamespace(
                package=[],
                out_dir='var/artifacts/packages',
                clean=True,
                sdist=True,
                wheel=True,
                no_isolation=False,
            )
        )
