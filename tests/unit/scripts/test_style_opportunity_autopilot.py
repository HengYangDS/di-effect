"""Tests for scripts.maintenance.style_opportunity_autopilot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import style_opportunity_autopilot

# ============================================================================
# Tests
# ============================================================================


def test_classify_config_issues_extracts_inline_array_opportunity():
    root = repo_root()
    scope = [root / '.config/lint']
    issues = [
        '.config/lint/toml/taplo.toml:8 inline arrays with >= 2 items must be multiline',
        'taplo trailing_comma must match .config/lint/toml/format-style.toml [trailing_comma]',
    ]
    opportunities, blockers = style_opportunity_autopilot._classify_config_issues(  # noqa: SLF001
        issues,
        scope,
    )
    assert len(opportunities) == 1
    assert opportunities[0]['kind'] == 'lint-toml-inline-array'
    assert opportunities[0]['path'] == '.config/lint/toml/taplo.toml'
    assert len(blockers) == 1


def test_parse_mdformat_unformatted_files_filters_scope():
    root = repo_root()
    scope = [root / '.config/lint']
    inside = root / '.config/lint/toml/README.md'
    outside = root / 'README.md'
    stdout = '\n'.join(
        [
            f'File "{inside}" is not formatted.',
            f'File "{outside}" is not formatted.',
        ]
    )
    opportunities = style_opportunity_autopilot._parse_mdformat_unformatted_files(  # noqa: SLF001
        stdout,
        '',
        root=root,
        scope_paths=scope,
    )
    assert len(opportunities) == 1
    assert opportunities[0]['path'] == '.config/lint/toml/README.md'
    assert opportunities[0]['kind'] == 'markdown-not-formatted'


def test_resolve_scope_paths_deduplicates_entries():
    root = repo_root()
    scopes = style_opportunity_autopilot._resolve_scope_paths(  # noqa: SLF001
        root,
        ['.config/lint', '.config/lint', str(root / '.config/lint')],
    )
    assert len(scopes) == 1
    assert scopes[0] == (root / '.config/lint').resolve()


def test_path_in_scope_matches_nested_file():
    root = repo_root()
    scope = [root / '.config/lint']
    assert style_opportunity_autopilot._path_in_scope(  # noqa: SLF001
        root,
        Path('.config/lint/toml/taplo.toml'),
        scope,
    )
    assert not style_opportunity_autopilot._path_in_scope(  # noqa: SLF001
        root,
        Path('README.md'),
        scope,
    )


def test_list_style_targets_cover_workflows_shell_and_dockerfiles(tmp_path: Path):
    workflow = tmp_path / '.github' / 'workflows' / 'ci.yml'
    shell_in_scripts = tmp_path / 'scripts' / 'demo.sh'
    shell_in_tools_scripts = tmp_path / 'tools' / 'demo' / 'scripts' / 'sync.sh'
    shell_outside_tools_scripts = tmp_path / 'tools' / 'demo' / 'bin' / 'skip.sh'
    dockerfile = tmp_path / 'tools' / 'demo' / 'Dockerfile.dev'
    for path in (
        workflow,
        shell_in_scripts,
        shell_in_tools_scripts,
        shell_outside_tools_scripts,
        dockerfile,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x\n', encoding='utf-8')
    workflow_targets = style_opportunity_autopilot._list_workflow_style_targets(tmp_path)  # noqa: SLF001
    shell_targets = style_opportunity_autopilot._list_shell_style_targets(tmp_path)  # noqa: SLF001
    docker_targets = style_opportunity_autopilot._list_dockerfile_style_targets(tmp_path)  # noqa: SLF001
    assert workflow_targets == [Path('.github/workflows/ci.yml')]
    assert Path('scripts/demo.sh') in shell_targets
    assert Path('tools/demo/scripts/sync.sh') in shell_targets
    assert Path('tools/demo/bin/skip.sh') not in shell_targets
    assert docker_targets == [Path('tools/demo/Dockerfile.dev')]


def test_discover_shell_format_opportunities_uses_shfmt(monkeypatch, tmp_path: Path):
    target = tmp_path / 'scripts' / 'demo.sh'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('echo hi\n', encoding='utf-8')
    monkeypatch.setattr(
        style_opportunity_autopilot.shutil,
        'which',
        lambda name: 'shfmt' if name == 'shfmt' else None,
    )
    monkeypatch.setattr(
        style_opportunity_autopilot,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0,
            stdout=str(target) + '\n',
            stderr='',
        ),
    )
    opportunities, blockers, tooling = (
        style_opportunity_autopilot._discover_shell_format_opportunities(  # noqa: SLF001
            tmp_path,
            [tmp_path / 'scripts'],
        )
    )
    assert blockers == []
    assert len(opportunities) == 1
    assert opportunities[0]['kind'] == 'shell-not-formatted'
    assert opportunities[0]['path'] == 'scripts/demo.sh'
    assert tooling['tool'] == 'shfmt'
    assert tooling['findings'] == 1
