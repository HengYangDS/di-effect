"""Tests for strict quality audit command assembly."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.docs.quality.strict.cli.audits as strict_audits
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.runtime_support.cache import cache_entry_matches_fingerprint
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_existing_scope_paths_filters_missing_entries(tmp_path: Path) -> None:
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'README.md').write_text('# Demo\n', encoding='utf-8')

    paths = strict_audits._existing_scope_paths(
        tmp_path,
        ('docs', 'changes', 'README.md'),
    )

    assert paths == ['docs', 'README.md']


def test_mdformat_mode_filters_missing_configured_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (tmp_path / 'docs' / 'skip.txt').write_text('skip\n', encoding='utf-8')
    write_toml_mapping_text_file(
        tmp_path / 'mdformat.toml',
        'wrap = 88\n'
        'end_of_line = "lf"\n'
        'extensions = ["gfm"]\n'
        'codeformatters = ["python"]\n'
        'exclude = ["docs/excluded/**"]\n',
    )
    monkeypatch.setattr(strict_audits, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('docs', 'changes'))
    calls = []

    def _fake_run_strict_mdformat_check(
        *,
        root: Path,
        config: str,
        files: list[str],
    ) -> int:
        calls.append((root, config, files))
        return 0

    monkeypatch.setattr(
        strict_audits,
        'run_strict_mdformat_check',
        _fake_run_strict_mdformat_check,
    )

    result = strict_audits._run_mode(
        'mdformat',
        args=TestNamespace(mdformat_config='mdformat.toml'),
        root=tmp_path,
    )

    assert result is not None
    code, command = result
    assert code == 0
    assert command == [
        'strict-mdformat',
        '--config',
        'mdformat.toml',
        '--check',
        'docs/guide.md',
    ]
    assert calls == [(tmp_path, 'mdformat.toml', ['docs/guide.md'])]


def test_markdownlint_command_projects_dirs_to_markdown_globs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'README.md').write_text('# Demo\n', encoding='utf-8')
    monkeypatch.setattr(strict_audits, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('docs', 'README.md'))

    def _fake_resolve_npx_command(*_args: object, **_kwargs: object) -> list[str]:
        return ['npx-md']

    monkeypatch.setattr(strict_audits, 'resolve_npx_command', _fake_resolve_npx_command)

    command = strict_audits._build_mode_command(
        'markdownlint',
        args=TestNamespace(markdownlint_config='strict.yaml'),
        root=tmp_path,
    )

    assert command == [
        'npx-md',
        '--config',
        'strict.yaml',
        '--no-globs',
        'docs/**/*.md',
        ':README.md',
    ]


def test_strict_audit_file_scoped_commands_use_mode_specific_runners(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(strict_audits, 'resolve_npx_command', lambda *_args, **_kwargs: ['npx-md'])
    args = TestNamespace(
        ruff_config='ruff.toml',
        markdownlint_config='markdownlint.yaml',
        mdformat_config='mdformat.toml',
        vale_config='vale.ini',
    )

    assert strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'ruff',
        args=args,
        root=tmp_path,
        files=('packages/demo.py',),
    ) == [
        'di-effect',
        'repo',
        'check',
        'quality',
        'ruff',
        'check',
        '--ruff-config',
        'ruff.toml',
        '--force-exclude',
        '--output-format',
        'json',
        '--output-file',
        'var/reports/quality/strict-ruff.json',
        'packages/demo.py',
    ]
    assert strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'markdownlint',
        args=args,
        root=tmp_path,
        files=('docs/guide.md',),
    ) == ['npx-md', '--config', 'markdownlint.yaml', '--no-globs', ':docs/guide.md']
    assert strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'mdformat',
        args=args,
        root=tmp_path,
        files=('docs/guide.md',),
    ) == ['strict-mdformat', '--config', 'mdformat.toml', '--check', 'docs/guide.md']
    assert strict_audits._build_mode_command_for_files(  # noqa: SLF001
        'vale',
        args=args,
        root=tmp_path,
        files=('docs/guide.md',),
    ) == ['vale', '--config', 'vale.ini', 'docs/guide.md']


def test_strict_audit_cache_path_defaults_to_primary_checkout(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'primary'
    worktree_root = tmp_path / 'worktree'
    primary_root.mkdir()
    worktree_root.mkdir()
    monkeypatch.setattr(
        strict_audit_cache,
        'resolve_primary_checkout_root',
        lambda _root: primary_root,
    )

    cache_path = strict_audit_cache.resolve_strict_audit_cache_path(worktree_root, None)

    assert cache_path == (primary_root / strict_audit_cache.DEFAULT_CACHE_PATH).resolve()


def test_strict_audit_cache_path_override_wins_over_shared_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'primary'
    worktree_root = tmp_path / 'worktree'
    override_path = tmp_path / 'override.json'
    primary_root.mkdir()
    worktree_root.mkdir()
    monkeypatch.setattr(
        strict_audit_cache,
        'resolve_primary_checkout_root',
        lambda _root: primary_root,
    )

    cache_path = strict_audit_cache.resolve_strict_audit_cache_path(
        worktree_root,
        None,
        env={strict_audit_cache.CACHE_PATH_ENV: str(override_path)},
    )
    relative_cache_path = strict_audit_cache.resolve_strict_audit_cache_path(
        worktree_root,
        'relative.json',
        env={strict_audit_cache.CACHE_PATH_ENV: str(override_path)},
    )

    assert cache_path == override_path.resolve()
    assert relative_cache_path == (worktree_root / 'relative.json').resolve()


def test_strict_audit_repo_state_runtime_is_worktree_neutral(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    first_root = tmp_path / 'first'
    second_root = tmp_path / 'second'
    for index, root in enumerate((first_root, second_root)):
        root.mkdir()
        write_toml_mapping_text_file(root / 'pyproject.toml', '[project]\nname = "demo"\n')
        (root / 'vale.ini').write_text('[*.md]\nBasedOnStyles = project\n', encoding='utf-8')
        (root / 'pyproject.toml').touch()
        (root / 'vale.ini').touch()
        for path in (root / 'pyproject.toml', root / 'vale.ini'):
            path.touch()
            path.stat()
        if index:
            (root / 'pyproject.toml').touch()
            (root / 'vale.ini').touch()

    class _Scope:
        def compute(self, _root: Path) -> dict[str, str]:
            return {'head': 'abc', 'dirty': 'def'}

    monkeypatch.setattr(strict_audit_cache, 'repo_state_scope', lambda _modes: _Scope())
    monkeypatch.setattr(strict_audit_cache, '_tool_tokens', lambda _modes: ('tool:vale:fixed',))

    first_state = strict_audit_cache.compute_repo_state(
        first_root,
        modes=['vale'],
        vale_config='vale.ini',
    )
    second_state = strict_audit_cache.compute_repo_state(
        second_root,
        modes=['vale'],
        vale_config='vale.ini',
    )

    assert first_state == second_state


def test_strict_audit_repo_state_scope_uses_configured_markdown_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_MARKDOWN_SCOPE',
        ('docs', 'README.md'),
    )
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_VALE_SCOPE', ('rules',))

    markdown_scope = strict_audit_cache.repo_state_scope(['markdownlint'])
    vale_scope = strict_audit_cache.repo_state_scope(['vale'])

    assert tuple(markdown_scope.path_globs) == ('docs/**/*.md', 'README.md')
    assert tuple(vale_scope.path_globs) == ('rules/**/*.md',)


def test_strict_audit_repo_state_scope_ignores_unscoped_skill_markdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_MARKDOWN_SCOPE',
        ('docs', 'rules', 'README.md'),
    )
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_VALE_SCOPE', ('docs', 'rules'))

    combined_scope = strict_audit_cache.repo_state_scope(['markdownlint', 'mdformat', 'vale'])

    assert not matches_any_path_glob(
        'skills/di-effect-quality-gate-triage/SKILL.md',
        combined_scope.path_globs,
    )
    assert matches_any_path_glob('docs/guides/reference/example.md', combined_scope.path_globs)


def test_strict_audit_fingerprint_is_worktree_and_mtime_neutral(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    first_root = tmp_path / 'first'
    second_root = tmp_path / 'second'
    for root, timestamp in ((first_root, 100), (second_root, 200)):
        (root / 'docs').mkdir(parents=True)
        write_toml_mapping_text_file(root / 'pyproject.toml', '[project]\nname = "demo"\n')
        (root / 'vale.ini').write_text('[*.md]\nBasedOnStyles = project\n', encoding='utf-8')
        (root / 'docs' / 'guide.md').write_text('# Guide\n', encoding='utf-8')
        for path in root.rglob('*'):
            if path.is_file():
                os.utime(path, (timestamp, timestamp))

    monkeypatch.setattr(strict_audit_cache, '_ENV_FINGERPRINT_SOURCES', ('pyproject.toml',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('docs',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_VALE_SCOPE', ('docs',))
    monkeypatch.setattr(strict_audit_cache, '_tool_tokens', lambda _modes: ('tool:vale:fixed',))

    first_fingerprint = strict_audit_cache.compute_fingerprint(
        first_root,
        modes=['vale'],
        vale_config='vale.ini',
    )
    second_fingerprint = strict_audit_cache.compute_fingerprint(
        second_root,
        modes=['vale'],
        vale_config='vale.ini',
    )

    assert first_fingerprint == second_fingerprint


def test_strict_audit_fingerprint_changes_when_governed_content_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs').mkdir()
    write_toml_mapping_text_file(tmp_path / 'pyproject.toml', '[project]\nname = "demo"\n')
    (tmp_path / 'vale.ini').write_text('[*.md]\nBasedOnStyles = project\n', encoding='utf-8')
    guide_path = tmp_path / 'docs' / 'guide.md'
    guide_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(strict_audit_cache, '_ENV_FINGERPRINT_SOURCES', ('pyproject.toml',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_MARKDOWN_SCOPE', ('docs',))
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_VALE_SCOPE', ('docs',))
    monkeypatch.setattr(strict_audit_cache, '_tool_tokens', lambda _modes: ('tool:vale:fixed',))

    before = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['vale'],
        vale_config='vale.ini',
    )
    guide_path.write_text('# Guide\n\nUpdated.\n', encoding='utf-8')
    after = strict_audit_cache.compute_fingerprint(
        tmp_path,
        modes=['vale'],
        vale_config='vale.ini',
    )

    assert before != after


def test_run_strict_audits_skips_when_cache_is_fresh(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff'])
    report_path = tmp_path / 'var/reports/quality/strict-ruff.json'
    report_path.parent.mkdir(parents=True)
    report_path.write_text('[]\n', encoding='utf-8')
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'fresh'
    )

    def _run_mode_should_not_run(*_args: object, **_kwargs: object) -> None:
        raise AssertionError('strict audit mode should be skipped on cache hit')

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode_should_not_run)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0


def test_run_strict_audits_skips_when_repo_state_is_fresh(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key(['ruff'])
    repo_state = {'head': 'abc', 'dirty': 'def', 'runtime': 'ghi'}
    report_path = tmp_path / 'var/reports/quality/strict-ruff.json'
    report_path.parent.mkdir(parents=True)
    report_path.write_text('[]\n', encoding='utf-8')
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'repo_state': repo_state}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'compute_repo_state',
        lambda *_args, **_kwargs: repo_state,
    )
    monkeypatch.setattr(
        strict_audit_cache,
        'compute_fingerprint',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('strict audit fingerprint should not run on repo-state hit')
        ),
    )

    def _run_mode_should_not_run(*_args: object, **_kwargs: object) -> None:
        raise AssertionError('strict audit mode should be skipped on repo-state hit')

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode_should_not_run)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0


def test_run_strict_audits_skips_cached_mode_only(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    markdownlint_key = strict_audit_cache.cache_key(['markdownlint'])
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {markdownlint_key: {'fingerprint': 'markdownlint-fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )

    def _fingerprint(_root: Path, *, modes: list[str], **_kwargs: object) -> str:
        return '{}-fresh'.format(','.join(modes))

    calls = []

    def _run_mode(mode: str, *, args: object, root: Path) -> object:
        calls.append(mode)
        return 0, [mode]

    monkeypatch.setattr(strict_audit_cache, 'compute_fingerprint', _fingerprint)
    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff', 'markdownlint'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0
    assert calls == ['ruff']
    cache_entries = strict_audit_cache.load_strict_audit_cache(cache_path)
    assert cache_entry_matches_fingerprint(
        cache_entries,
        key=strict_audit_cache.cache_key(['ruff']),
        fingerprint='ruff-fresh',
    )


@pytest.mark.parametrize(
    ('mode', 'files'),
    [
        ('ruff', ('packages/demo.py',)),
        ('markdownlint', ('docs/guide.md',)),
        ('mdformat', ('docs/guide.md',)),
        ('vale', ('docs/guide.md',)),
    ],
)
def test_run_strict_audits_reuses_clean_mode_cache_for_changed_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    mode: str,
    files: tuple[str, ...],
) -> None:
    cache_path = tmp_path / 'strict_audits.json'
    cache_key = strict_audit_cache.cache_key([mode])
    if mode == 'mdformat':
        write_toml_mapping_text_file(tmp_path / 'mdformat.toml', 'wrap = 88\n')
    cached_repo_state = {'head': 'old-head', 'dirty': 'old-dirty', 'runtime': 'same-runtime'}
    current_repo_state = {'head': 'new-head', 'dirty': 'new-dirty', 'runtime': 'same-runtime'}
    write_json_document(
        cache_path,
        {
            'version': strict_audit_cache.CACHE_VERSION,
            'entries': {cache_key: {'repo_state': cached_repo_state}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    calls = []

    monkeypatch.setattr(
        strict_audit_cache,
        'compute_repo_state',
        lambda *_args, **_kwargs: current_repo_state,
    )
    monkeypatch.setattr(strict_audit_cache, 'compute_fingerprint', lambda *_args, **_kwargs: 'new')
    monkeypatch.setattr(strict_audits, '_git_worktree_clean', lambda _root: True)

    def _run_mode_should_not_run(*_args: object, **_kwargs: object) -> None:
        raise AssertionError('full strict audit mode should not run for scoped cache reuse')

    def _changed_scoped_files_between_heads(*_args: object, **kwargs: object) -> tuple[str, ...]:
        assert kwargs['mode'] == mode
        return files

    def _run_mode_for_files(
        scoped_mode: str,
        *,
        args: object,
        root: Path,
        files: tuple[str, ...],
    ) -> object:
        calls.append((scoped_mode, root, files))
        return 0, [scoped_mode, *files]

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode_should_not_run)
    monkeypatch.setattr(
        strict_audits,
        '_changed_scoped_files_between_heads',
        _changed_scoped_files_between_heads,
    )
    monkeypatch.setattr(strict_audits, '_run_mode_for_files', _run_mode_for_files)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=[mode],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=str(cache_path),
        ),
        root=tmp_path,
    )

    assert result == 0
    assert calls == [(mode, tmp_path, files)]
    cache_entries = strict_audit_cache.load_strict_audit_cache(cache_path)
    assert cache_entry_matches_fingerprint(cache_entries, key=cache_key, fingerprint='new')


def test_run_strict_audits_runs_explicit_paths_with_strict_vale_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    docs = tmp_path / 'docs'
    changes = tmp_path / 'openspec' / 'changes' / 'archive'
    skills = tmp_path / 'skills'
    docs.mkdir()
    changes.mkdir(parents=True)
    skills.mkdir()
    (docs / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (changes / 'proposal.md').write_text('# Proposal\n', encoding='utf-8')
    (skills / 'SKILL.md').write_text('# Skill\n', encoding='utf-8')
    (tmp_path / 'notes.txt').write_text('skip\n', encoding='utf-8')
    monkeypatch.setattr(
        strict_audit_cache,
        'QUALITY_STRICT_VALE_SCOPE',
        ('docs', 'openspec/changes', 'README.md'),
    )
    commands = []

    def _run_command(*args: object, **_kwargs: object) -> TestNamespace:
        commands.append(args[0])
        return TestNamespace(returncode=0, stdout='')

    monkeypatch.setattr(strict_audits, 'run_command', _run_command)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            paths=[
                docs / 'guide.md',
                changes / 'proposal.md',
                skills / 'SKILL.md',
                tmp_path / 'notes.txt',
            ],
            mode=['vale'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=True,
            cache_path=None,
        ),
        root=tmp_path,
    )

    assert result == 0
    assert commands == [
        [
            'vale',
            '--config',
            'vale.ini',
            'docs/guide.md',
            'openspec/changes/archive/proposal.md',
        ]
    ]


def test_run_strict_audits_rejects_explicit_paths_for_non_vale_modes(
    tmp_path: Path,
) -> None:
    result = strict_audits.run_strict_audits(
        TestNamespace(
            paths=[tmp_path / 'docs' / 'guide.md'],
            mode=['ruff'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=False,
            cache_path=None,
        ),
        root=tmp_path,
    )

    assert result == 2


def test_vale_scoped_cache_reuse_requires_clean_worktree(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cached_repo_state = {'head': 'old-head', 'dirty': 'old-dirty', 'runtime': 'same-runtime'}
    current_repo_state = {'head': 'new-head', 'dirty': 'new-dirty', 'runtime': 'same-runtime'}
    cache_entries = {
        strict_audit_cache.cache_key(['vale']): {'repo_state': cached_repo_state},
    }
    monkeypatch.setattr(
        strict_audit_cache,
        'compute_repo_state',
        lambda *_args, **_kwargs: current_repo_state,
    )
    monkeypatch.setattr(strict_audits, '_git_worktree_clean', lambda _root: False)
    monkeypatch.setattr(
        strict_audits,
        '_changed_scoped_files_between_heads',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('dirty worktree should block scoped reuse before git diff')
        ),
    )

    result = strict_audits._changed_files_for_mode_cache_reuse(  # noqa: SLF001
        cache_entries,
        root=tmp_path,
        args=TestNamespace(vale_config='vale.ini'),
        mode='vale',
    )

    assert result is None


def test_run_strict_audits_executes_uncached_modes_in_parallel_order(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []

    def _run_mode(mode: str, *, args: object, root: Path) -> object:
        calls.append((mode, root))
        return 0, [mode]

    monkeypatch.setattr(strict_audits, '_run_mode', _run_mode)
    monkeypatch.setattr(strict_audits, '_strict_audit_workers', lambda mode_count: mode_count)

    result = strict_audits.run_strict_audits(
        TestNamespace(
            mode=['ruff', 'mdformat'],
            refresh_baselines=False,
            continue_on_failure=False,
            ruff_config='ruff.toml',
            markdownlint_config='markdownlint.yaml',
            mdformat_config='mdformat.toml',
            vale_config='vale.ini',
            cache=False,
            cache_path=None,
        ),
        root=tmp_path,
    )

    assert result == 0
    assert sorted(calls) == [('mdformat', tmp_path), ('ruff', tmp_path)]


def test_changed_markdown_files_between_heads_filters_to_vale_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    docs = tmp_path / 'docs'
    rules = tmp_path / 'rules'
    docs.mkdir()
    rules.mkdir()
    (docs / 'guide.md').write_text('# Guide\n', encoding='utf-8')
    (rules / 'policy.md').write_text('# Policy\n', encoding='utf-8')
    monkeypatch.setattr(strict_audit_cache, 'QUALITY_STRICT_VALE_SCOPE', ('docs',))

    def _run_command(*_args: object, **_kwargs: object) -> TestNamespace:
        return TestNamespace(
            returncode=0,
            stdout='docs/guide.md\nrules/policy.md\ndocs/raw.txt\n',
        )

    monkeypatch.setattr(strict_audits, 'run_command', _run_command)

    result = strict_audits._changed_markdown_files_between_heads(  # noqa: SLF001
        tmp_path,
        cached_head='old',
        current_head='new',
        scope=('docs', 'rules'),
    )

    assert result == ('docs/guide.md',)


def test_emit_summary_includes_mode_elapsed(monkeypatch: pytest.MonkeyPatch) -> None:
    lines = []
    monkeypatch.setattr(strict_audits, 'emit_line', lines.append)

    strict_audits._emit_summary(  # noqa: SLF001
        [{'mode': 'ruff', 'exit_code': 0, 'elapsed': 1.234}]
    )

    assert lines == ['strict-audit ruff: exit_code=0 elapsed=1.23s']
