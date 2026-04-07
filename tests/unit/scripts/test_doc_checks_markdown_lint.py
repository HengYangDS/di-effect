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


def test_build_markdownlint_command_uses_no_globs_literal_paths_when_tool_available():
    command = module._build_markdownlint_command(  # noqa: SLF001
        ['docs/guides/reference/spec-workflow.md']
    )

    assert command == [
        module.sys.executable,
        '-m',
        'scripts.run.doc_checks_markdown_lint',
        '--cache',
        'docs/guides/reference/spec-workflow.md',
    ]


def test_build_markdownlint_command_filters_ignored_generated_targets():
    command = module._build_markdownlint_command(  # noqa: SLF001
        [
            'docs/_generated/governance_mapping.md',
            'docs/guides/reference/spec-workflow.md',
        ]
    )

    assert 'docs/_generated/governance_mapping.md' not in command
    assert 'docs/guides/reference/spec-workflow.md' in command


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
