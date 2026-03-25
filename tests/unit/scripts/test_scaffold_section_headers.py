"""Tests for scripts.maintenance.scaffold_section_headers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import scaffold_section_headers as module

# ============================================================================
# Tests
# ============================================================================


def test_filter_non_markdown_drops_markdown_suffixes():
    filtered = module._filter_non_markdown(  # noqa: SLF001
        ['docs/a.md', 'scripts/check.py', 'README.markdown', 'tools/run.sh']
    )
    assert filtered == ['scripts/check.py', 'tools/run.sh']


def test_run_requires_paths_or_changed_only(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    args = type(
        'Args',
        (),
        {
            'paths': [],
            'changed_only': False,
            'base': None,
            'head': None,
            'check_only': False,
        },
    )()

    code = module._run(args)  # noqa: SLF001

    assert code == 2


def test_run_delegates_to_section_governance(tmp_path: Path, monkeypatch):
    script_path = tmp_path / 'scripts'
    script_path.mkdir(parents=True, exist_ok=True)
    target = script_path / 'x.py'
    target.write_text('print("ok")\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001

    captured = {}

    def _fake_delegate(argv):
        captured['argv'] = list(argv)
        return 0

    monkeypatch.setattr(module.check_section_governance, 'main', _fake_delegate)
    args = type(
        'Args',
        (),
        {
            'paths': [target],
            'changed_only': False,
            'base': None,
            'head': None,
            'check_only': True,
        },
    )()

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    assert '--check' in captured['argv']
    assert 'scripts/x.py' in captured['argv']


def test_resolve_changed_paths_uses_git_defaults_when_window_unspecified(
    tmp_path: Path, monkeypatch
):
    captured = {}

    def _fake_changed(root, base=None, head=None):  # noqa: ANN001
        captured['root'] = root
        captured['base'] = base
        captured['head'] = head
        return ['scripts/x.py']

    monkeypatch.setattr(module, 'git_changed_files', _fake_changed)  # noqa: SLF001

    changed = module._resolve_changed_paths(tmp_path, base=None, head=None)  # noqa: SLF001

    assert changed == ['scripts/x.py']
    assert captured == {'root': tmp_path, 'base': None, 'head': None}


def test_resolve_changed_paths_defers_to_resolve_diff_base_without_custom_fallback(
    tmp_path: Path,
    monkeypatch,
):
    captured = {}

    def _fake_resolve(root, base, **kwargs):  # noqa: ANN001
        captured['root'] = root
        captured['base'] = base
        captured['kwargs'] = kwargs
        return 'origin/trunk'

    monkeypatch.setattr(module, 'resolve_diff_base', _fake_resolve)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base=None, head=None: [f'{root}:{base}:{head}'],  # noqa: ARG005, E731, SLF001
    )

    changed = module._resolve_changed_paths(tmp_path, base=None, head='HEAD')  # noqa: SLF001

    assert changed == [f'{tmp_path}:origin/trunk:HEAD']
    assert captured['root'] == tmp_path
    assert captured['base'] is None
    assert captured['kwargs'] == {'use_upstream': True}
