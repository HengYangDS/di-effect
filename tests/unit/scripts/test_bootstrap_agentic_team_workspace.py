"""Tests for scripts.ops.bootstrap_agentic_team_workspace."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.runtime import typer
from scripts.ops import bootstrap_agentic_team_workspace as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_tracking_port_parses_valid_value():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {'DI_EFFECT_YOUTRACK_PORT': '9090'},
        )
        == 9090
    )


def test_resolve_work_tracking_port_falls_back_on_invalid_value():
    assert (  # noqa: SLF001
        module._resolve_work_tracking_port(
            'youtrack',
            {'DI_EFFECT_YOUTRACK_PORT': 'invalid'},
        )
        == 8081
    )


def test_resolve_work_tracking_port_returns_zero_for_non_youtrack():
    assert module._resolve_work_tracking_port('gitlab', {}) == 0  # noqa: SLF001


def test_resolve_curated_skills_prefers_csv():
    skills = module._resolve_curated_skills(  # noqa: SLF001
        csv_value='linear,gh-fix-ci',
        list_file=Path('missing.txt'),
    )
    assert skills == ['linear', 'gh-fix-ci']


def test_resolve_curated_skills_reads_file(tmp_path):
    skill_file = tmp_path / 'skills.txt'
    write_text(
        skill_file,
        '# comment\nlinear\nnotion-spec-to-implementation\n',
        encoding='utf-8',
        ensure_parent=True,
    )
    skills = module._resolve_curated_skills(  # noqa: SLF001
        csv_value='',
        list_file=skill_file,
    )
    assert skills == ['linear', 'notion-spec-to-implementation']


def test_build_curated_skill_install_command_includes_paths():
    command = module._build_curated_skill_install_command(  # noqa: SLF001
        installer_script=Path('/tmp/install.py'),
        skill_names=['linear', 'gh-address-comments'],
        skills_dest='/tmp/skills',
    )
    assert '--repo' in command
    assert 'openai/skills' in command
    assert 'skills/.curated/linear' in command
    assert 'skills/.curated/gh-address-comments' in command
    assert command[-2:] == ['--dest', '/tmp/skills']


def test_load_role_matrix_template_uses_default_when_missing(tmp_path):
    payload = module._load_role_matrix_template(tmp_path / 'missing.json')  # noqa: SLF001
    assert isinstance(payload, dict)
    assert 'roles' in payload
    assert 'pm' in payload['roles']


def test_apply_role_matrix_provider_overrides_rewrites_tracking_tokens():
    payload = {
        'defaults': {'mcp_server_sets': {'coordination': ['work-tracking', 'memory']}},
        'roles': {
            'pm': {'required_mcp_servers': ['youtrack', 'di-effect-runbook']},
            'dev': {'required_mcp_servers': ['gitlab', 'filesystem']},
        },
    }
    rendered = module._apply_role_matrix_provider_overrides(  # noqa: SLF001
        payload,
        work_server='gitlab',
    )
    assert rendered['defaults']['mcp_server_sets']['coordination'] == ['gitlab', 'memory']
    assert rendered['roles']['pm']['required_mcp_servers'] == ['gitlab', 'di-effect-runbook']
    assert rendered['roles']['dev']['required_mcp_servers'] == ['gitlab', 'filesystem']


def test_resolve_skill_install_root_prefers_explicit_dest(tmp_path):
    root = module._resolve_skill_install_root(  # noqa: SLF001
        installer_script=tmp_path / 'install.py',
        skills_dest=str(tmp_path / 'skills'),
    )
    assert root == (tmp_path / 'skills').resolve()


def test_resolve_mcp_profile_requires_explicit_value(tmp_path):
    with pytest.raises(typer.BadParameter, match='--mcp-profile is required'):
        module._resolve_mcp_profile(None, root=tmp_path)  # noqa: SLF001


def test_resolve_mcp_profile_accepts_alias():
    root = Path(__file__).resolve().parents[3]
    assert module._resolve_mcp_profile('agentic-core', root=root) == 'default'  # noqa: SLF001
