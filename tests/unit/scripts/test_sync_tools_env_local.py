"""Tests for scripts.maintenance.sync_tools_env_local."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import sync_tools_env_local as sync_env

# ============================================================================
# Tests
# ============================================================================


def test_build_local_text_aligns_structure_and_preserves_local_values():
    example_text = (
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# Section A\n'
        'A=default-a\n'
        'B=default-b\n'
        '\n'
        '# Section B\n'
        'C=default-c\n'
    )
    local_text = (
        '# old\n'
        'A=local-a\n'
        'C=local-c\n'
        'EXTRA=legacy\n'
    )

    rendered, metrics = sync_env._build_local_text(  # noqa: SLF001
        example_text=example_text,
        local_text=local_text,
    )

    assert '# Tools Environment Local (gitignored)' in rendered
    assert 'A=local-a' in rendered
    assert 'B=default-b' in rendered
    assert 'C=local-c' in rendered
    assert 'EXTRA=legacy' not in rendered
    assert metrics['dropped_extras'] == 1
    assert metrics['extras'] == ['EXTRA']


def test_run_returns_nonzero_in_check_mode_when_drift(tmp_path, monkeypatch):
    root = tmp_path
    env_dir = root / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)

    example_path = env_dir / '.env.tools.example'
    local_path = env_dir / '.env.tools.local'
    example_path.write_text(
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        'A=default\n',
        encoding='utf-8',
    )
    local_path.write_text(
        '# ===\n'
        '# Tools Environment Local (gitignored)\n'
        '# ===\n'
        '\n'
        'A=custom\n'
        'EXTRA=1\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(sync_env, 'repo_root', lambda: root)
    args = SimpleNamespace(
        example_file='.config/env/tools/.env.tools.example',
        local_file='.config/env/tools/.env.tools.local',
        apply=False,
        check=True,
    )
    assert sync_env._run(args) == 1  # noqa: SLF001


def test_run_apply_rewrites_local_to_template_layout(tmp_path, monkeypatch):
    root = tmp_path
    env_dir = root / '.config' / 'env' / 'tools'
    env_dir.mkdir(parents=True, exist_ok=True)

    example_path = env_dir / '.env.tools.example'
    local_path = env_dir / '.env.tools.local'
    example_path.write_text(
        '# ===\n'
        '# Tools Environment Example\n'
        '# ===\n'
        '\n'
        '# S1\n'
        'A=default-a\n'
        '# S2\n'
        'B=default-b\n',
        encoding='utf-8',
    )
    local_path.write_text('A=override-a\nB=override-b\n', encoding='utf-8')

    monkeypatch.setattr(sync_env, 'repo_root', lambda: root)
    args = SimpleNamespace(
        example_file='.config/env/tools/.env.tools.example',
        local_file='.config/env/tools/.env.tools.local',
        apply=True,
        check=False,
    )
    assert sync_env._run(args) == 0  # noqa: SLF001
    aligned = local_path.read_text(encoding='utf-8')
    assert '# Tools Environment Local (gitignored)' in aligned
    assert 'A=override-a' in aligned
    assert 'B=override-b' in aligned
    assert aligned.endswith('\n')
