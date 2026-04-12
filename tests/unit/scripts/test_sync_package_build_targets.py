"""Tests for scripts.sync.sync_package_build_targets."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.package_catalog import PackageRecord
from scripts.sync import sync_package_build_targets as sync
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _package_record(root: Path, directory_name: str, package_name: str) -> PackageRecord:
    """Return one minimal tracked package record."""
    pyproject_path = root / 'packages' / directory_name / 'pyproject.toml'
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        pyproject_path, '[project]\nname = "{0}"\nversion = "0.3.0"\n'.format(package_name)
    )
    return PackageRecord(
        name=package_name,
        directory=pyproject_path.parent,
        pyproject_path=pyproject_path,
        project={'name': package_name},
        data={},
    )


# ============================================================================
# Tests
# ============================================================================


def test_render_target_blocks_include_legal_files():
    block = sync._render_target_blocks('di_effect_pkg_a')  # noqa: SLF001
    assert '[tool.hatch.build.targets.wheel]' in block
    assert '[tool.hatch.build.targets.wheel.force-include]' in block
    assert '"../../LICENSE" = "LICENSE"' in block
    assert '[tool.hatch.build.targets.sdist.force-include]' in block
    assert '"../../NOTICE" = "NOTICE"' in block


def test_replace_or_append_sections_replaces_existing_force_include():
    lines = [
        '[tool.hatch.build.targets.wheel]',
        'include = ["/src/old_module"]',
        'sources = ["src"]',
        '',
        '[tool.hatch.build.targets.wheel.force-include]',
        '"../../OLD_LICENSE" = "LICENSE"',
        '',
        '[tool.hatch.build.targets.sdist.force-include]',
        '"../../OLD_NOTICE" = "NOTICE"',
    ]
    block = sync._render_target_blocks('di_effect_pkg_a')  # noqa: SLF001
    updated = sync._replace_or_append_sections(lines, block)  # noqa: SLF001
    assert updated == block


def test_sync_targets_uses_package_catalog_records(monkeypatch, tmp_path: Path) -> None:
    compat_package = _package_record(tmp_path, 'compat-local', 'di-effect-compat')
    core_package = _package_record(tmp_path, 'di-effect-core', 'di-effect-core')
    rendered_modules = []
    messages = []

    monkeypatch.setattr(
        sync,
        'collect_package_records_or_raise',
        lambda *, root: [compat_package, core_package],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        sync,
        '_render_target_blocks',
        lambda module: rendered_modules.append(module) or ['[managed.targets]'],
    )  # noqa: SLF001
    monkeypatch.setattr(sync, 'emit_line', messages.append)  # noqa: SLF001

    exit_code = sync._sync_targets(tmp_path, check=True)  # noqa: SLF001

    assert exit_code == 1
    assert rendered_modules == ['di_effect_compat', 'di_effect_core']
    assert messages == [
        'Package build targets out of sync:',
        '- packages/compat-local/pyproject.toml',
        '- packages/di-effect-core/pyproject.toml',
    ]
