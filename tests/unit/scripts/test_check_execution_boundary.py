"""Tests for scripts.checks.check_execution_boundary."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_execution_boundary as module


# ============================================================================
# Tests
# ============================================================================


def test_parse_justfile_recipes_collects_body_commands():
    content = (
        'policy:\n'
        '    just docker-gate-up\n'
        '    just docker-gate-exec args="python -m scripts.run.run_policy"\n'
        '\n'
        'docs:\n'
        '    just docker-gate-up\n'
    )
    recipes = module._parse_justfile_recipes(content)  # noqa: SLF001
    assert 'policy' in recipes
    assert recipes['policy'][0].strip() == 'just docker-gate-up'
    assert recipes['docs'][0].strip() == 'just docker-gate-up'


def test_check_justfile_boundary_flags_host_python(tmp_path: Path):
    justfile = tmp_path / 'justfile'
    justfile.write_text(
        '\n'.join(
            [
                'policy:',
                '    python -m scripts.run.run_policy',
                'lint:',
                '    just docker-gate-up',
                '    just docker-gate-exec args="python -m scripts.run.run_mypy"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = module._check_justfile_boundary(tmp_path)  # noqa: SLF001
    assert any('uses host python directly: policy' in issue for issue in issues)


def test_check_unattended_git_policy_reports_mismatch(tmp_path: Path):
    policy = tmp_path / '.config' / 'tooling' / 'agents' / 'git.unattended.toml'
    policy.parent.mkdir(parents=True, exist_ok=True)
    policy.write_text(
        '\n'.join(
            [
                'branch_strategy = "agent"',
                'auto_include_unrelated = false',
                'auto_include_untracked = false',
                'auto_commit = false',
                'auto_push = true',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = module._check_unattended_git_policy(tmp_path)  # noqa: SLF001
    assert any('branch_strategy' in issue for issue in issues)
    assert any('auto_push' in issue for issue in issues)


def test_collect_issues_passes_for_minimal_boundary(tmp_path: Path):
    (tmp_path / '.githooks').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'scripts' / 'run').mkdir(parents=True, exist_ok=True)
    (tmp_path / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)

    just_lines = []
    for recipe in module.DOCKER_REQUIRED_RECIPES:  # noqa: SLF001
        just_lines.extend(
            [
                f'{recipe}:',
                '    just docker-gate-up',
                '    just docker-gate-exec args="python -m scripts.run.run_ci_pipeline --mode fast"',
                '',
            ]
        )
    (tmp_path / 'justfile').write_text('\n'.join(just_lines), encoding='utf-8', newline='\n')

    (tmp_path / '.githooks' / 'pre-commit').write_text(
        '\n'.join(
            [
                'DI_EFFECT_ALLOW_HOST_GATES',
                'DOCKER_GATE_SERVICE',
                '_ensure_docker_gate',
                '_run_with_index_lock_retry',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (tmp_path / '.githooks' / 'pre-push').write_text(
        '\n'.join(
            [
                'DOCKER_GATE_SERVICE',
                '_ensure_docker_gate',
                'DI_EFFECT_PRE_PUSH_STRICT',
                '--check-hosted-templates',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (tmp_path / 'scripts' / 'run' / 'run_ci_pipeline.py').write_text(
        '\n'.join(
            [
                'def _enforce_docker_gate_policy():',
                '    _ = "DI_EFFECT_ALLOW_HOST_GATES"',
                '    _ = "DI_EFFECT_IN_DOCKER_GATE"',
                '    _ = "Local CI pipeline must run inside Docker gate."',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (tmp_path / '.config' / 'tooling' / 'agents' / 'git.unattended.toml').write_text(
        '\n'.join(
            [
                'branch_strategy = "task"',
                'auto_include_unrelated = true',
                'auto_include_untracked = true',
                'auto_commit = true',
                'auto_push = false',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []
