"""Tests for Python module scaffold command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import pytest

import di_effect_tooling.repo.module_layout.normalization.control as module_layout_normalization
import di_effect_tooling.repo.scaffold.module as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _patch_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> List[str]:
    """Patch command filesystem and reporting dependencies."""

    def _load_schema(*, root: object) -> object:
        return module_layout_normalization.load_module_layout_schema()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_module_layout_schema', _load_schema)
    return capture_emit_lines(monkeypatch, module)


def _args(path: str, **overrides: object) -> TestNamespace:
    """Build command args."""
    values = {
        'path': Path(path),
        'kind': 'library',
        'public_symbol': [],
        'overwrite': False,
        'check': False,
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_run_module_scaffold_writes_governed_library_module(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = _patch_command(monkeypatch, tmp_path)

    exit_code = module._run_scaffold_module(  # noqa: SLF001
        _args('packages/example/widget.py', public_symbol=['build_widget'])
    )

    target = tmp_path / 'packages' / 'example' / 'widget.py'
    text = target.read_text(encoding='utf-8')
    assert exit_code == 0
    assert messages == ['Wrote: packages/example/widget.py']
    assert '# Imports' in text
    assert '# Exports' not in text
    assert '__all__' not in text
    assert '# Public API' in text
    assert 'def build_widget() -> None:' in text


def test_run_module_scaffold_refuses_existing_target_without_force(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = _patch_command(monkeypatch, tmp_path)
    target = tmp_path / 'packages' / 'example' / 'widget.py'
    target.parent.mkdir(parents=True)
    target.write_text('original\n', encoding='utf-8')

    exit_code = module._run_scaffold_module(_args('packages/example/widget.py'))  # noqa: SLF001

    assert exit_code == 1
    assert target.read_text(encoding='utf-8') == 'original\n'
    assert messages == [
        'Scaffold already exists. Use --overwrite to replace:',
        '  packages/example/widget.py',
    ]


def test_run_module_scaffold_refuses_non_python_target(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = _patch_command(monkeypatch, tmp_path)

    exit_code = module._run_scaffold_module(_args('packages/example/widget.txt'))  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Module scaffold target must be a .py file.']


def test_run_module_scaffold_renders_declaration_only_package_boundary(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_command(monkeypatch, tmp_path)

    exit_code = module._run_scaffold_module(  # noqa: SLF001
        _args('packages/example/domain/__init__.py', public_symbol=['leak'])
    )

    text = (tmp_path / 'packages' / 'example' / 'domain' / '__init__.py').read_text(
        encoding='utf-8'
    )
    assert exit_code == 0
    assert text == '"""Domain package boundary."""\n'
    assert '# Imports' not in text
    assert '__all__' not in text


def test_run_delegates_through_prepared_command(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_prepared(payload: object, *, runner: object) -> int:
        captured['payload'] = payload
        captured['runner'] = runner
        return 7

    monkeypatch.setattr(module, 'run_local_prepared_command', _fake_prepared)

    exit_code = module.run(
        ctx=object(),
        path=Path('packages/example/widget.py'),
        kind='library',
        public_symbol=['build_widget'],
        overwrite=False,
        check=False,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 7
    assert captured['runner'] is module._run_scaffold_module  # noqa: SLF001
    assert captured['payload']['path'] == Path('packages/example/widget.py')
    assert captured['payload']['public_symbol'] == ['build_widget']
