"""Tests for .githooks/commit-msg."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import io
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import ModuleType
from types import SimpleNamespace

from di_effect_compat.contextlib import nullcontext
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _load_commit_msg_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'commit-msg'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('commit_msg_hook', str(script_path))
        spec = importlib.util.spec_from_loader('commit_msg_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load commit-msg hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


commit_msg_hook = _load_commit_msg_module()

# ============================================================================
# Tests
# ============================================================================


def test_load_config_uses_canonical_toml_mapping_loader(monkeypatch, tmp_path: Path) -> None:
    config_path = tmp_path / '.config' / 'tooling' / 'agents' / 'git.toml'
    write_toml_mapping_text_file(config_path, '[meta]\n', ensure_parent=True)
    captured = {}

    def _fake_load_toml_mapping(path):  # noqa: ANN001
        captured['path'] = path
        return {
            'commit_types': ['feat', 'fix', 'ops'],
            'commit_subject_max': 88,
        }

    config_module = ModuleType('di_effect_core.exceptions.config')
    config_module.ConfigError = ValueError
    exceptions_module = ModuleType('di_effect_core.exceptions')
    exceptions_module.__path__ = []
    exceptions_module.config = config_module
    core_module = ModuleType('di_effect_core')
    core_module.__path__ = []
    core_module.exceptions = exceptions_module

    files_module = ModuleType('di_effect_stdlib.config.loaders.files')
    files_module.load_toml_mapping = _fake_load_toml_mapping
    loaders_module = ModuleType('di_effect_stdlib.config.loaders')
    loaders_module.__path__ = []
    loaders_module.files = files_module
    config_pkg_module = ModuleType('di_effect_stdlib.config')
    config_pkg_module.__path__ = []
    config_pkg_module.loaders = loaders_module
    stdlib_module = ModuleType('di_effect_stdlib')
    stdlib_module.__path__ = []
    stdlib_module.config = config_pkg_module

    monkeypatch.setitem(sys.modules, 'di_effect_core', core_module)
    monkeypatch.setitem(sys.modules, 'di_effect_core.exceptions', exceptions_module)
    monkeypatch.setitem(sys.modules, 'di_effect_core.exceptions.config', config_module)
    monkeypatch.setitem(sys.modules, 'di_effect_stdlib', stdlib_module)
    monkeypatch.setitem(sys.modules, 'di_effect_stdlib.config', config_pkg_module)
    monkeypatch.setitem(sys.modules, 'di_effect_stdlib.config.loaders', loaders_module)
    monkeypatch.setitem(sys.modules, 'di_effect_stdlib.config.loaders.files', files_module)

    types, subject_max = commit_msg_hook._load_config(tmp_path)  # noqa: SLF001

    assert types == ['feat', 'fix', 'ops']
    assert subject_max == 88
    assert captured['path'] == config_path


def test_main_reads_subject_via_canonical_text_module(monkeypatch, tmp_path: Path) -> None:
    message_path = tmp_path / 'COMMIT_EDITMSG'
    message_path.write_text('ignored\n', encoding='utf-8')
    captured = {}

    def _fake_open_text(path, **kwargs):  # noqa: ANN001
        captured['path'] = path
        captured['kwargs'] = kwargs
        return nullcontext(io.StringIO('feat: task | subject\n'))

    monkeypatch.setattr(commit_msg_hook, '_REPO_ROOT', tmp_path)
    monkeypatch.setattr(
        commit_msg_hook,
        'load_stdlib_text_module',
        lambda: SimpleNamespace(open_text=_fake_open_text),
    )
    monkeypatch.setattr(
        commit_msg_hook,
        'load_tooling_commands_module',
        lambda: SimpleNamespace(EXTERNAL_TEXT_ERRORS='strict'),
    )
    monkeypatch.setattr(commit_msg_hook, '_load_config', lambda _root: (['feat'], 72))
    monkeypatch.setattr(commit_msg_hook.sys, 'argv', ['commit-msg', str(message_path)])

    code = commit_msg_hook.main()

    assert code == 0
    assert captured['path'] == message_path
    assert captured['kwargs'] == {'errors': 'strict'}
