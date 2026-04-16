"""Tests for scripts.run.doc_checks_markdown_lint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import doc_checks_markdown_lint as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_cache_hit_skip(monkeypatch, tmp_path: Path):
    messages = []
    config_key = module._cache_key(Path(module.MARKDOWNLINT_CONFIG))  # noqa: SLF001

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_cache_enabled', lambda **kwargs: True)
    monkeypatch.setattr(module, 'resolve_cache_path', lambda **kwargs: tmp_path / 'cache.json')
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {config_key: {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_command should not be invoked on cache hit')
        ),
    )
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )

    exit_code = module.main(['--cache', 'docs/guide.md'])

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: cache hit.']


def test_main_filters_ignored_generated_targets_before_running(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        module,
        '_filter_ignored_paths',
        lambda paths: ['docs/guides/reference/spec-workflow.md'],
    )

    def _fake_run(paths, *, cache, cache_path):
        captured['paths'] = list(paths)
        captured['cache'] = cache
        captured['cache_path'] = cache_path
        return 0

    monkeypatch.setattr(module, '_run_scoped_markdownlint', _fake_run)

    exit_code = module.main(
        [
            '--cache',
            'docs/_generated/governance_mapping.md',
            'docs/guides/reference/spec-workflow.md',
        ]
    )

    assert exit_code == 0
    assert captured == {
        'paths': ['docs/guides/reference/spec-workflow.md'],
        'cache': True,
        'cache_path': None,
    }


def test_main_skips_when_all_targets_are_ignored(monkeypatch):
    messages = []
    monkeypatch.setattr(module, '_filter_ignored_paths', lambda paths: [])
    monkeypatch.setattr(
        module,
        '_run_scoped_markdownlint',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_scoped_markdownlint should not run for ignored-only targets')
        ),
    )
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )

    exit_code = module.main(['docs/_generated/governance_mapping.md'])

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: no markdown files to check.']


def test_run_scoped_markdownlint_only_persists_successful_results(monkeypatch, tmp_path: Path):
    saved = []
    config_key = module._cache_key(Path(module.MARKDOWNLINT_CONFIG))  # noqa: SLF001

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_cache_enabled', lambda **kwargs: True)
    monkeypatch.setattr(module, 'resolve_cache_path', lambda **kwargs: tmp_path / 'cache.json')
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        module, '_build_direct_markdownlint_command', lambda paths: ['lint', *paths]
    )
    monkeypatch.setattr(
        module,
        'save_cache_entries',
        lambda **kwargs: saved.append(kwargs),
    )

    class _Result:
        def __init__(self, returncode: int) -> None:
            self.returncode = returncode

    monkeypatch.setattr(module, 'run_command', lambda *args, **kwargs: _Result(1))
    assert (
        module._run_scoped_markdownlint(  # noqa: SLF001
            ['docs/guide.md'],
            cache=True,
            cache_path=None,
        )
        == 1
    )
    assert saved == []

    monkeypatch.setattr(module, 'run_command', lambda *args, **kwargs: _Result(0))
    assert (
        module._run_scoped_markdownlint(  # noqa: SLF001
            ['docs/guide.md'],
            cache=True,
            cache_path=None,
        )
        == 0
    )
    assert len(saved) == 1
    assert saved[0]['entries'][config_key] == {'fingerprint': 'abc'}


def test_build_direct_markdownlint_command_falls_back_to_npx(monkeypatch):
    monkeypatch.setattr(module, 'resolve_npx_command', lambda *args, **kwargs: None)

    command = module._build_direct_markdownlint_command(['docs/guide.md'])  # noqa: SLF001

    assert command == [
        'npx',
        '--yes',
        module.MARKDOWN_LINT_NPX_PACKAGE,
        '--config',
        str(module.MARKDOWNLINT_CONFIG),
        '--no-globs',
        ':docs/guide.md',
    ]


def test_run_scoped_markdownlint_emits_error_when_command_is_missing(monkeypatch, tmp_path: Path):
    errors = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_cache_enabled', lambda **kwargs: False)
    monkeypatch.setattr(module, '_build_direct_markdownlint_command', lambda paths: ['npx', *paths])
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError('missing executable')),
    )
    monkeypatch.setattr(
        module,
        'emit_check_error',
        lambda label, *, reason: errors.append((label, reason)),
    )

    exit_code = module._run_scoped_markdownlint(  # noqa: SLF001
        ['docs/guide.md'],
        cache=None,
        cache_path=None,
    )

    assert exit_code == 2
    assert errors == [
        (
            'Markdown lint',
            'unable to launch markdownlint-cli2: missing executable',
        )
    ]
