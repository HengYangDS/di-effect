"""Tests for task-worktree post-create command environments."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.repo.task_worktree.post_create.environment as module

# ============================================================================
# Tests
# ============================================================================


def test_build_post_create_command_env_binds_target_and_unsets_parent_python(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def fake_apply_pythonpath(**kwargs: object) -> Dict[str, str]:
        captured.update(kwargs)
        return {
            'CONDA_PREFIX': '/primary/conda',
            'DI_EFFECT_PYTHON': '/primary/python',
            'PATH': 'path',
            'REQUESTS_CA_BUNDLE': str(tmp_path / 'missing.pem'),
            'SSL_CERT_FILE': str(tmp_path / 'cert.pem'),
            'VIRTUAL_ENV': '/primary/venv',
        }

    monkeypatch.setattr(module, 'apply_pythonpath', fake_apply_pythonpath)
    (tmp_path / 'cert.pem').write_text('', encoding='utf-8')

    env = module.build_post_create_command_env(
        tmp_path,
        {'DI_EFFECT_PYTHON': '/primary/python'},
    )

    assert captured == {
        'env': {'DI_EFFECT_PYTHON': '/primary/python'},
        'root': tmp_path,
        'bind_current_python': False,
    }
    assert env['DI_EFFECT_REPO_ROOT'] == str(tmp_path)
    assert env['SSL_CERT_FILE'] == str(tmp_path / 'cert.pem')
    assert 'CONDA_PREFIX' not in env
    assert 'DI_EFFECT_PYTHON' not in env
    assert 'REQUESTS_CA_BUNDLE' not in env
    assert 'VIRTUAL_ENV' not in env
