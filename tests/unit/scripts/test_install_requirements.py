"""Tests for scripts.env.install_requirements."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.env import install_requirements

# ============================================================================
# Tests
# ============================================================================


def test_resolve_requirements_path_prefers_lock(tmp_path: Path):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    lock_path = requirements_dir / 'requirements-dev.lock'
    txt_path = requirements_dir / 'requirements-dev.txt'
    lock_path.write_text('lock\n', encoding='utf-8')
    txt_path.write_text('txt\n', encoding='utf-8')

    resolved = install_requirements._resolve_requirements_path(  # noqa: SLF001
        root=tmp_path,
        group='dev',
    )

    assert resolved == lock_path


def test_resolve_requirements_path_falls_back_to_txt(tmp_path: Path):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    txt_path = requirements_dir / 'requirements-dev.txt'
    txt_path.write_text('txt\n', encoding='utf-8')

    resolved = install_requirements._resolve_requirements_path(  # noqa: SLF001
        root=tmp_path,
        group='dev',
    )

    assert resolved == txt_path


def test_resolve_requirements_path_requires_lock(tmp_path: Path):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.txt').write_text('txt\n', encoding='utf-8')

    try:
        install_requirements._resolve_requirements_path(  # noqa: SLF001
            root=tmp_path,
            group='dev',
            require_lock=True,
        )
    except FileNotFoundError as exc:
        assert 'requirements-dev.lock' in str(exc)
    else:  # pragma: no cover - defensive
        raise AssertionError('expected FileNotFoundError when --require-lock is set')


def test_build_install_command_for_pip(tmp_path: Path):
    command = install_requirements._build_install_command(  # noqa: SLF001
        installer='pip',
        requirements_path=tmp_path / 'requirements.lock',
        python_cmd='python3.12',
    )

    assert command == [
        'python3.12',
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '-r',
        str(tmp_path / 'requirements.lock'),
    ]


def test_main_dry_run_prints_lock_first_command(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')

    code = install_requirements.main(
        [
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
            '--upgrade-pip',
            '--dry-run',
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    assert 'pip install --disable-pip-version-check --upgrade' in captured.out
    assert 'requirements-dev.lock' in captured.out


def test_main_returns_error_when_required_lock_missing(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.txt').write_text('txt\n', encoding='utf-8')

    code = install_requirements.main(
        [
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
        ]
    )

    captured = capsys.readouterr()
    assert code == 1
    assert 'requirements-dev.lock' in captured.err
