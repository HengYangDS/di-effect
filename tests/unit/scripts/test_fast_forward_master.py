"""Tests for scripts.git.fast_forward_master portability defaults."""

from types import SimpleNamespace

from scripts.git import fast_forward_master as module


def test_resolve_default_source_ref_prefers_origin_dev():
    def _fake_ref_exists(_root, ref):  # noqa: ANN001
        return ref == 'origin/dev'

    original = module.git_ref_exists
    try:
        module.git_ref_exists = _fake_ref_exists
        assert module._resolve_default_source_ref(module.SCRIPT_ROOT) == 'origin/dev'  # noqa: SLF001
    finally:
        module.git_ref_exists = original


def test_resolve_default_source_ref_falls_back_to_origin_develop():
    def _fake_ref_exists(_root, ref):  # noqa: ANN001
        return ref == 'origin/develop'

    original = module.git_ref_exists
    try:
        module.git_ref_exists = _fake_ref_exists
        assert module._resolve_default_source_ref(module.SCRIPT_ROOT) == 'origin/develop'  # noqa: SLF001
    finally:
        module.git_ref_exists = original


def test_resolve_default_target_ref_prefers_remote_default_branch():
    original_resolve = module.resolve_remote_default_branch
    original_exists = module.git_ref_exists
    try:
        module.resolve_remote_default_branch = lambda _root: 'origin/release'  # noqa: E731
        module.git_ref_exists = lambda _root, ref: ref == 'origin/release'  # noqa: E731
        assert module._resolve_default_target_ref(module.SCRIPT_ROOT) == 'origin/release'  # noqa: SLF001
    finally:
        module.resolve_remote_default_branch = original_resolve
        module.git_ref_exists = original_exists


def test_resolve_default_target_ref_prefers_origin_main_before_master():
    seen = []

    def _fake_ref_exists(_root, ref):  # noqa: ANN001
        seen.append(ref)
        return ref == 'origin/main'

    original_resolve = module.resolve_remote_default_branch
    original_exists = module.git_ref_exists
    try:
        module.resolve_remote_default_branch = lambda _root: None  # noqa: E731
        module.git_ref_exists = _fake_ref_exists
        assert module._resolve_default_target_ref(module.SCRIPT_ROOT) == 'origin/main'  # noqa: SLF001
    finally:
        module.resolve_remote_default_branch = original_resolve
        module.git_ref_exists = original_exists
    assert seen == ['origin/main']


def test_run_requires_source_when_default_resolution_fails(monkeypatch, capsys):
    args = SimpleNamespace(source=None, target='origin/main', push=False)

    monkeypatch.setattr(
        module,
        '_run_git',
        lambda _args, *, root, capture_output=False: SimpleNamespace(returncode=0),
    )
    monkeypatch.setattr(module, '_resolve_default_source_ref', lambda _root: None)

    exit_code = module._run(args, root=module.SCRIPT_ROOT)  # noqa: SLF001

    captured = capsys.readouterr()
    assert exit_code == 2
    assert 'pass --source' in captured.err
