"""Tests for di_effect_tooling.work_tracking.youtrack_admin_recovery."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.work_tracking import youtrack_admin_recovery as module

# ============================================================================
# Helpers
# ============================================================================

_AUTH_MODULE = {
    'id': 'hub-auth',
    'name': 'Hub',
    'type': 'CoreauthmoduleJSON',
    'disabled': False,
}


def _login_detail(detail_id: str, login: str) -> dict:
    return {
        'type': 'LoginuserdetailsJSON',
        'id': detail_id,
        'authModule': dict(_AUTH_MODULE),
        'login': login,
    }


def _email_detail(detail_id: str, email: str) -> dict:
    return {
        'type': 'EmailuserdetailsJSON',
        'id': detail_id,
        'authModule': dict(_AUTH_MODULE),
        'email': {'email': email},
    }


class _FakeHubApi(object):
    def __init__(self, *, user: dict, password: str) -> None:
        self.user = json.loads(json.dumps(user))
        self.active_password = str(password)
        self.create_counter = 0

    def search_users(self, query: str) -> List[Dict[str, object]]:
        token = str(query or '')
        if token.startswith('login:'):
            exact = token[6:]
            if str(self.user.get('login', '') or '') == exact:
                return [json.loads(json.dumps(self.user))]
            return []
        haystack = [
            str(self.user.get('login', '') or ''),
            str(self.user.get('name', '') or ''),
        ] + [
            module.verification_helpers.detail_identifier(item)
            for item in self.user.get('details', [])
        ]
        if any(token and token in item for item in haystack):
            return [json.loads(json.dumps(self.user))]
        return []

    def get_user(self, user_id: str) -> Dict[str, object]:
        assert user_id == str(self.user.get('id'))
        return json.loads(json.dumps(self.user))

    def list_user_details(self) -> List[Dict[str, object]]:
        return json.loads(json.dumps(self.user.get('details', [])))

    def list_auth_modules(self) -> List[Dict[str, object]]:
        return [json.loads(json.dumps(_AUTH_MODULE))]

    def update_user(self, *, user_id: str, body: Dict[str, object]) -> Dict[str, object]:
        assert user_id == str(self.user.get('id'))
        if 'login' in body:
            self.user['login'] = str(body['login'])
        if 'name' in body:
            self.user['name'] = str(body['name'])
        profile = body.get('profile')
        if isinstance(profile, dict):
            self.user.setdefault('profile', {})
            email = profile.get('email')
            if isinstance(email, dict):
                current = self.user.setdefault('profile', {})
                if email.get('email') is None:
                    current.pop('email', None)
                else:
                    current['email'] = json.loads(json.dumps(email))
        return json.loads(json.dumps(self.user))

    def delete_user_detail(self, *, user_id: str, detail_id: str) -> None:
        assert user_id == str(self.user.get('id'))
        self.user['details'] = [
            item for item in self.user.get('details', []) if str(item.get('id')) != detail_id
        ]

    def create_login_detail(
        self,
        *,
        user_id: str,
        auth_module_id: str,
        login: str,
        password: str,
    ) -> Dict[str, object]:
        assert user_id == str(self.user.get('id'))
        assert auth_module_id == _AUTH_MODULE['id']
        self.create_counter += 1
        detail = _login_detail('created-{0}'.format(self.create_counter), login)
        self.user.setdefault('details', []).append(detail)
        self.active_password = str(password)
        return json.loads(json.dumps(detail))

    def resolve_credentials(
        self,
        *,
        auth_module_id: str,
        username: str,
        password: str,
    ) -> Optional[Dict[str, object]]:
        assert auth_module_id == _AUTH_MODULE['id']
        if str(password) != self.active_password:
            return None
        for item in self.user.get('details', []):
            if module.verification_helpers.detail_identifier(item) == str(username):
                payload = json.loads(json.dumps(item))
                payload['user'] = {
                    'id': str(self.user.get('id')),
                    'login': str(self.user.get('login')),
                }
                return payload
        return None


def _args(**overrides) -> SimpleNamespace:
    base = {
        'target_login': 'admin',
        'display_name': '',
        'user_id': '',
        'password': '',
        'password_env': 'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD',
        'clear_profile_email': True,
        'prune_extra_details': True,
        'apply': False,
        'timeout_seconds': 3,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'output_json': 'var/artifacts/work_tracking/youtrack_admin_recovery.test.json',
        'use_mcp_auth_token_fallback': True,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _patch_runtime(
    monkeypatch,
    tmp_path: Path,
    fake: _FakeHubApi,
    extra_env: Optional[Dict[str, str]] = None,
):
    env = {
        'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8080',
        'DI_EFFECT_YOUTRACK_TOKEN': 'token',
    }
    if extra_env:
        env.update(extra_env)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'load_work_tracking_env',
        lambda **_kwargs: (
            dict(env),
            {'token_fallback_applied': False, 'url_fallback_applied': False},
        ),
    )
    monkeypatch.setattr(module, 'HubApi', lambda **_kwargs: fake)
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)


# ============================================================================
# Tests
# ============================================================================


def test_run_reports_ready_when_runtime_is_already_converged(tmp_path, monkeypatch):
    fake = _FakeHubApi(
        user={
            'id': 'user-1',
            'login': 'admin',
            'name': 'admin',
            'profile': {},
            'details': [_login_detail('detail-admin', 'admin')],
        },
        password='stable-pass',
    )
    _patch_runtime(
        monkeypatch,
        tmp_path,
        fake,
        extra_env={'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD': 'stable-pass'},
    )

    exit_code = module.run(_args())

    report = tmp_path / Path('var/artifacts/work_tracking/youtrack_admin_recovery.test.json')
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert exit_code == 0
    assert payload['status'] == 'ready'
    assert payload['metrics']['planned_actions'] == 0
    assert payload['verification']['pre_target_login']['ok'] is True
    assert payload['pre_state']['target_login_detail_count'] == 1


def test_run_apply_resets_password_and_prunes_aliases(tmp_path, monkeypatch):
    fake = _FakeHubApi(
        user={
            'id': 'user-1',
            'login': 'yheng',
            'name': 'heng',
            'profile': {'email': {'email': 'heng@example.com', 'verified': True}},
            'details': [
                _login_detail('detail-admin', 'admin'),
                _login_detail('detail-yheng', 'yheng'),
                _email_detail('detail-email', 'heng@example.com'),
            ],
        },
        password='old-pass',
    )
    _patch_runtime(
        monkeypatch,
        tmp_path,
        fake,
        extra_env={'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD': 'new-pass'},
    )

    exit_code = module.run(
        _args(apply=True, output_json='var/artifacts/work_tracking/recovery.apply.json')
    )

    report = tmp_path / Path('var/artifacts/work_tracking/recovery.apply.json')
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert exit_code == 0
    assert payload['status'] == 'applied'
    assert fake.user['login'] == 'admin'
    assert fake.user['name'] == 'admin'
    assert module.verification_helpers.extract_profile_email(fake.user) == ''
    assert [
        module.verification_helpers.detail_identifier(item) for item in fake.user['details']
    ] == ['admin']
    assert payload['verification']['post_target_login']['ok'] is True
    retired = payload['verification']['retired_identifiers']
    assert retired['attempted'] is True
    assert all(item['status'] == 'invalid-credentials' for item in retired['checks'])


def test_run_blocks_when_target_login_detail_is_missing_without_password(tmp_path, monkeypatch):
    fake = _FakeHubApi(
        user={
            'id': 'user-1',
            'login': 'admin',
            'name': 'admin',
            'profile': {},
            'details': [_login_detail('detail-yheng', 'yheng')],
        },
        password='old-pass',
    )
    _patch_runtime(monkeypatch, tmp_path, fake, extra_env={})

    exit_code = module.run(
        _args(apply=True, output_json='var/artifacts/work_tracking/recovery.blocked.json')
    )

    report = tmp_path / Path('var/artifacts/work_tracking/recovery.blocked.json')
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert exit_code == 1
    assert payload['status'] == 'blocked'
    assert any('target login detail is missing' in item for item in payload['blockers'])
    assert [
        module.verification_helpers.detail_identifier(item) for item in fake.user['details']
    ] == ['yheng']
    assert all(item['status'] == 'blocked' for item in payload['actions'])


def test_run_detects_duplicate_target_login_details(tmp_path, monkeypatch):
    fake = _FakeHubApi(
        user={
            'id': 'user-1',
            'login': 'admin',
            'name': 'admin',
            'profile': {},
            'details': [
                _login_detail('detail-admin-1', 'admin'),
                _login_detail('detail-admin-2', 'admin'),
            ],
        },
        password='stable-pass',
    )
    _patch_runtime(
        monkeypatch,
        tmp_path,
        fake,
        extra_env={'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD': 'stable-pass'},
    )

    exit_code = module.run(_args(output_json='var/artifacts/work_tracking/recovery.duplicate.json'))

    report = tmp_path / Path('var/artifacts/work_tracking/recovery.duplicate.json')
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert exit_code == 1
    assert payload['status'] == 'changes-required'
    assert payload['metrics']['planned_actions'] == 1
    assert payload['plan'][0]['action'] == 'delete-user-detail'
