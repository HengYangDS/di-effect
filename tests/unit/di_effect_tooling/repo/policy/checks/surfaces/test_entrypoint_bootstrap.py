"""Tests for entrypoint bootstrap helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap as module
from tests._factories import write_text_fixture

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands')

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_missing_repo_root_discovery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'checks' / 'demo.py',
        (
            'import sys\n'
            'from pathlib import Path\n'
            'from repo_path_bootstrap import bootstrap_entrypoint\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            '_ = bootstrap_entrypoint(_SCRIPT_PATH)\n\n'
            "if __name__ == '__main__':\n"
            '    raise SystemExit(0)\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ((COMMAND_ROOT / 'checks').as_posix(),))
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    issues = module.collect_entrypoint_bootstrap_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/demo.py:3: repo root discovery missing before first repo import'
    ]


def test_collect_issues_flags_repo_bootstrap_call_after_runtime_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'ops' / 'demo.py',
        (
            'import sys\n'
            'from pathlib import Path\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            'for _repo_root in _SCRIPT_PATH.parents:\n'
            "    if not (_repo_root / 'repo_path_bootstrap.py').is_file():\n"
            '        continue\n'
            '    repo_root_value = str(_repo_root)\n'
            '    if repo_root_value not in sys.path:\n'
            '        sys.path.insert(0, repo_root_value)\n'
            '    break\n'
            'else:\n'
            "    raise RuntimeError('missing')\n\n"
            'from repo_path_bootstrap import bootstrap_entrypoint\n'
            'from di_effect_tooling.repo.demo import cli\n\n'
            '_ = bootstrap_entrypoint(_SCRIPT_PATH)\n\n'
            "if __name__ == '__main__':\n"
            '    raise SystemExit(0)\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ((COMMAND_ROOT / 'ops').as_posix(),))
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    issues = module.collect_entrypoint_bootstrap_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/ops/demo.py:16: bootstrap_entrypoint(...) missing before first top-level repo package import'
    ]


def test_collect_issues_flags_missing_repo_path_bootstrap_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'docs' / 'demo.py',
        (
            'from di_effect_tooling.docs.demo import main\n\n'
            "if __name__ == '__main__':\n"
            '    raise SystemExit(main())\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ((COMMAND_ROOT / 'docs').as_posix(),))
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    issues = module.collect_entrypoint_bootstrap_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/docs/demo.py: direct-run entrypoint missing repo_path_bootstrap import'
    ]


def test_collect_issues_accept_repo_path_run_module_main_wrapper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'maintenance' / 'demo.py',
        (
            'import sys\n'
            'from pathlib import Path\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            'for _repo_root in _SCRIPT_PATH.parents:\n'
            "    if not (_repo_root / 'repo_path_bootstrap.py').is_file():\n"
            '        continue\n'
            '    repo_root_value = str(_repo_root)\n'
            '    if repo_root_value not in sys.path:\n'
            '        sys.path.insert(0, repo_root_value)\n'
            '    break\n'
            'else:\n'
            "    raise RuntimeError('missing')\n\n"
            'from repo_path_bootstrap import run_module_main\n\n'
            'def main() -> int:\n'
            "    return run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')\n\n"
            "if __name__ == '__main__':\n"
            '    raise SystemExit(main())\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(
        module, 'REPO_PATH_EXPECTED_ROOTS', ((COMMAND_ROOT / 'maintenance').as_posix(),)
    )
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    assert module.collect_entrypoint_bootstrap_issues(tmp_path) == []


def test_collect_issues_flags_missing_command_run_path_guard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'run' / 'demo.py',
        (
            'from pathlib import Path\n'
            'from repo_path_bootstrap import bootstrap_entrypoint\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            '_ = bootstrap_entrypoint(_SCRIPT_PATH)\n'
            'import di_effect_tooling.repo.demo as demo\n\n'
            "if __name__ == '__main__':\n"
            '    raise SystemExit(0)\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ())
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    issues = module.collect_entrypoint_bootstrap_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py:2: repo root discovery missing before first repo import'
    ]


def test_collect_issues_flags_missing_command_run_bootstrap_call_before_runtime_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'run' / 'demo.py',
        (
            'import sys\n'
            'from pathlib import Path\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            'for _repo_root in _SCRIPT_PATH.parents:\n'
            "    if not (_repo_root / 'repo_path_bootstrap.py').is_file():\n"
            '        continue\n'
            '    repo_root_value = str(_repo_root)\n'
            '    if repo_root_value not in sys.path:\n'
            '        sys.path.insert(0, repo_root_value)\n'
            '    break\n'
            'else:\n'
            "    raise RuntimeError('missing')\n\n"
            'from repo_path_bootstrap import bootstrap_entrypoint\n'
            'import di_effect_tooling.repo.demo as demo\n\n'
            '_ = bootstrap_entrypoint(_SCRIPT_PATH)\n\n'
            "if __name__ == '__main__':\n"
            '    raise SystemExit(0)\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ())
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    issues = module.collect_entrypoint_bootstrap_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py:16: bootstrap_entrypoint(...) missing before first top-level repo package import'
    ]


def test_collect_issues_accept_command_run_module_main_wrapper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_ROOT / 'run' / 'demo.py',
        (
            'import sys\n'
            'from pathlib import Path\n\n'
            '_SCRIPT_PATH = Path(__file__).resolve()\n'
            'for _repo_root in _SCRIPT_PATH.parents:\n'
            "    if not (_repo_root / 'repo_path_bootstrap.py').is_file():\n"
            '        continue\n'
            '    repo_root_value = str(_repo_root)\n'
            '    if repo_root_value not in sys.path:\n'
            '        sys.path.insert(0, repo_root_value)\n'
            '    break\n'
            'else:\n'
            "    raise RuntimeError('missing')\n\n"
            'from repo_path_bootstrap import run_module_main\n\n'
            'def main() -> int:\n'
            "    return run_module_main(_SCRIPT_PATH, 'di_effect_tooling.demo.cli')\n\n"
            "if __name__ == '__main__':\n"
            '    raise SystemExit(main())\n'
        ),
    )
    monkeypatch.setattr(module, 'RETIRED_ENTRYPOINT_ROOT', COMMAND_ROOT.as_posix())
    monkeypatch.setattr(module, 'REPO_PATH_EXPECTED_ROOTS', ())
    monkeypatch.setattr(module, 'RUN_BOOTSTRAP_ROOT', (COMMAND_ROOT / 'run').as_posix())
    monkeypatch.setattr(module, 'IGNORED_PATHS', frozenset())

    assert module.collect_entrypoint_bootstrap_issues(tmp_path) == []
