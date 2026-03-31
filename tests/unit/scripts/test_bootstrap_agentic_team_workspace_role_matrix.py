"""Role-matrix portability tests for bootstrap_agentic_team_workspace."""

import json

from scripts.ops import bootstrap_agentic_team_workspace_role_matrix as module


def test_resolve_role_matrix_human_login_prefers_explicit_env(monkeypatch):
    payload = {
        '_meta': {'seat_plan': {'human_login': 'template-owner'}},
        'control_plane': {'human_admin': {'login': 'template-owner'}},
    }
    monkeypatch.setenv(module.AGENTIC_HUMAN_LOGIN_ENV, 'portable-owner')
    monkeypatch.setenv('USERNAME', 'shell-owner')

    assert module._resolve_role_matrix_human_login(payload) == 'portable-owner'  # noqa: SLF001


def test_resolve_role_matrix_human_login_prefers_template_override_over_shell_user(monkeypatch):
    payload = {
        '_meta': {'seat_plan': {'human_login': 'template-owner'}},
        'control_plane': {'human_admin': {'login': 'template-owner'}},
    }
    monkeypatch.delenv(module.AGENTIC_HUMAN_LOGIN_ENV, raising=False)
    monkeypatch.setenv('USERNAME', 'shell-owner')
    monkeypatch.setenv('USER', 'shell-owner')

    assert module._resolve_role_matrix_human_login(payload) == 'template-owner'  # noqa: SLF001


def test_resolve_role_matrix_human_login_uses_process_user_when_template_is_generic(monkeypatch):
    payload = {
        '_meta': {'seat_plan': {'human_login': module.DEFAULT_HUMAN_LOGIN}},
        'control_plane': {'human_admin': {'login': module.DEFAULT_HUMAN_LOGIN}},
    }
    monkeypatch.delenv(module.AGENTIC_HUMAN_LOGIN_ENV, raising=False)
    monkeypatch.delenv('USERNAME', raising=False)
    monkeypatch.setenv('USER', 'shell-owner')

    assert module._resolve_role_matrix_human_login(payload) == 'shell-owner'  # noqa: SLF001


def test_resolve_role_matrix_human_login_falls_back_to_default(monkeypatch):
    monkeypatch.delenv(module.AGENTIC_HUMAN_LOGIN_ENV, raising=False)
    monkeypatch.delenv('USERNAME', raising=False)
    monkeypatch.delenv('USER', raising=False)

    assert module._resolve_role_matrix_human_login({}) == module.DEFAULT_HUMAN_LOGIN  # noqa: SLF001


def test_load_role_matrix_template_returns_deep_copy_for_default_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    first = module._load_role_matrix_template(tmp_path / 'missing.json')  # noqa: SLF001
    first['_meta']['seat_plan']['human_login'] = 'mutated-owner'

    second = module._load_role_matrix_template(tmp_path / 'missing.json')  # noqa: SLF001
    assert second['_meta']['seat_plan']['human_login'] == module.DEFAULT_HUMAN_LOGIN


def test_write_role_matrix_preserves_meta_and_applies_human_login(monkeypatch, tmp_path):
    template_path = tmp_path / 'role-matrix.template.json'
    output_path = tmp_path / 'role-matrix.json'
    template_path.write_text(
        json.dumps(
            {
                '_meta': {
                    'design_principles': ['SSOT'],
                    'seat_plan': {'human_login': module.DEFAULT_HUMAN_LOGIN},
                    'notes': ['preserve-me'],
                },
                'control_plane': {
                    'human_admin': {
                        'login': module.DEFAULT_HUMAN_LOGIN,
                        'persona': 'Human principal',
                    }
                },
            },
            indent=2,
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv(module.AGENTIC_HUMAN_LOGIN_ENV, 'portable-owner')

    assert module._write_role_matrix(  # noqa: SLF001
        template_path=template_path,
        output_path=output_path,
        work_provider='youtrack',
        work_server='youtrack',
        dry_run=False,
    )

    rendered = json.loads(output_path.read_text(encoding='utf-8'))
    assert rendered['_meta']['design_principles'] == ['SSOT']
    assert rendered['_meta']['notes'] == ['preserve-me']
    assert rendered['_meta']['seat_plan']['human_login'] == 'portable-owner'
    assert rendered['control_plane']['human_admin']['login'] == 'portable-owner'
    assert rendered['_meta']['generated_by'] == 'scripts.ops.bootstrap_agentic_team_workspace'
    assert rendered['_meta']['work_provider'] == 'youtrack'
    assert rendered['_meta']['work_tracking_server'] == 'youtrack'
