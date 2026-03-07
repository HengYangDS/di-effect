"""Tests for scripts.sync.sync_internal_imports_policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts.sync import sync_internal_imports_policy

# ============================================================================
# Helpers
# ============================================================================


def _seed_policy(tmp_path: Path, *, include_path_allowed: bool) -> None:
    lines = [
        '[scan]',
        'roots = ["scripts", "tools"]',
        'layering_exempt_path_prefixes = []',
        '',
        '[rules]',
        'layer4_internal_prefixes = []',
        'forbidden_core_primitive_class_names = []',
        '',
        '[layers]',
        'enabled = true',
        '',
        '[[layers.package_layers]]',
        'package = "di-effect-data"',
        'layer = "tier2"',
        '',
        '[[layers.package_layers]]',
        'package = "di-effect-tooling"',
        'layer = "tooling"',
        '',
        '[[layers.path_layers]]',
        'path_prefix = "scripts/"',
        'layer = "scripts"',
        '',
        '[[layers.path_layers]]',
        'path_prefix = "tools/"',
        'layer = "tools"',
        '',
        '[[layers.allowed_layer_imports]]',
        'source_layer = "scripts"',
        'target_layers = ["tier2", "tooling"]',
        '',
        '[[layers.allowed_layer_imports]]',
        'source_layer = "tools"',
        'target_layers = ["tier2", "tooling"]',
    ]
    if include_path_allowed:
        lines.extend(
            [
                '',
                '[[layers.path_allowed_packages]]',
                'path_prefix = "scripts/"',
                'packages = ["di-effect-tooling"]',
                '',
                '[[layers.path_allowed_packages]]',
                'path_prefix = "tools/"',
                'packages = []',
            ]
        )
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'internal_imports.toml'
    write_text(policy_path, '\n'.join(lines) + '\n', encoding='utf-8', ensure_parent=True)


def _seed_sources(tmp_path: Path) -> None:
    write_text(
        tmp_path / 'scripts' / 'runner.py',
        'import di_effect_data\n',
        encoding='utf-8',
        ensure_parent=True,
    )
    write_text(
        tmp_path / 'tools' / 'tool.py',
        'import di_effect_tooling\n',
        encoding='utf-8',
        ensure_parent=True,
    )


def _load_path_allowed(tmp_path: Path) -> dict:
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'internal_imports.toml'
    payload = tomllib.loads(read_text(policy_path, encoding='utf-8'))
    rows = payload['layers'].get('path_allowed_packages', [])
    mapping = {}
    for row in rows:
        path_prefix = row['path_prefix']
        if not path_prefix.endswith('/'):
            path_prefix += '/'
        mapping[path_prefix] = tuple(row.get('packages', []))
    return mapping


# ============================================================================
# Tests
# ============================================================================


def test_run_check_detects_drift_and_apply_updates(monkeypatch, tmp_path):
    _seed_policy(tmp_path, include_path_allowed=True)
    _seed_sources(tmp_path)
    monkeypatch.setattr(sync_internal_imports_policy, 'repo_root', lambda: tmp_path)

    assert sync_internal_imports_policy._run(SimpleNamespace(check=True)) == 1  # noqa: SLF001
    assert sync_internal_imports_policy._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001

    mapping = _load_path_allowed(tmp_path)
    assert mapping['scripts/'] == ('di-effect-data',)
    assert mapping['tools/'] == ('di-effect-tooling',)


def test_run_check_passes_when_policy_is_synced(monkeypatch, tmp_path):
    _seed_policy(tmp_path, include_path_allowed=True)
    _seed_sources(tmp_path)
    monkeypatch.setattr(sync_internal_imports_policy, 'repo_root', lambda: tmp_path)

    assert sync_internal_imports_policy._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001
    assert sync_internal_imports_policy._run(SimpleNamespace(check=True)) == 0  # noqa: SLF001


def test_run_creates_path_allowed_blocks_when_missing(monkeypatch, tmp_path):
    _seed_policy(tmp_path, include_path_allowed=False)
    _seed_sources(tmp_path)
    monkeypatch.setattr(sync_internal_imports_policy, 'repo_root', lambda: tmp_path)

    assert sync_internal_imports_policy._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001
    mapping = _load_path_allowed(tmp_path)
    assert mapping['scripts/'] == ('di-effect-data',)
    assert mapping['tools/'] == ('di-effect-tooling',)
