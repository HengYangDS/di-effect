"""Governance guards for bootstrap-safe env command surfaces."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_ROOT = resolve_repo_root(__file__)
_ACTIVE_SURFACES = (
    Path('justfile'),
    Path('docs/onboarding/getting-started.md'),
    Path('docs/guides/reference/runbook-registry.md'),
    Path('docs/guides/reference/ide-tooling.md'),
    Path('docs/_generated/quality_tooling_inventory.md'),
    Path('openspec/specs/kernel/spec.md'),
)
_REQUIRED_SURFACE_SNIPPETS: Dict[Path, Tuple[str, ...]] = {
    Path('justfile'): (
        'di-effect env doctor',
        'di-effect env apply',
        'di-effect env python --ensure',
        'di-effect env install --group dev',
        'di-effect env install --group optional-pydantic2-governance',
        'di-effect env doctor --work-provider',
        'di-effect env apply --work-provider',
    ),
    Path('docs/onboarding/getting-started.md'): (
        'di-effect env apply',
        'di-effect env doctor',
        'di-effect env python --ensure',
    ),
    Path('docs/guides/reference/runbook-registry.md'): (
        'di-effect env doctor',
        'di-effect env apply',
        'di-effect env python --ensure',
        'di-effect env install --group dev',
        'di-effect env install --group optional-pydantic2',
        'di-effect env install --group optional-pydantic1',
    ),
    Path('docs/guides/reference/ide-tooling.md'): ('di-effect env python --ensure',),
    Path('docs/_generated/quality_tooling_inventory.md'): (
        'di-effect env doctor',
        'di-effect env install --group optional-pydantic2-governance',
    ),
    Path('openspec/specs/kernel/spec.md'): (
        'di-effect env doctor --repo-root <repo-root>',
        'di-effect env apply',
        'di-effect env python --ensure',
        'di-effect env install --group dev --print-path',
    ),
}
_RUNTIME_HINT_FILES = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/build/execution.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/requirements_sync.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/dev_toolchain.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/root.py'
    ),
)
_REQUIRED_HINT_SSOT_SNIPPETS: Dict[Path, Tuple[str, ...]] = {
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py'): (
        "build_command_plane_tool_text('env.apply')",
        "build_command_plane_tool_text('env.python', '--ensure')",
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/package/build/execution.py'): (
        "build_command_plane_tool_text('env.apply')",
        "build_command_plane_tool_text('env.python', '--ensure')",
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/requirements_sync.py'
    ): ("build_command_plane_tool_text('env.apply')",),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/dev_toolchain.py'
    ): (
        "build_command_plane_tool_text('env.apply')",
        "build_command_plane_tool_text('env.python', '--ensure')",
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/root.py'
    ): (
        "build_command_plane_tool_text('env.apply')",
        "build_command_plane_tool_text('env.python', '--ensure')",
    ),
}
_REMOVED_ENV_COMMAND_ALIAS_FILES = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/commands.py'),
)
_NO_EXPORT_NOISE_FILES = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/control.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/control.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/dev.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/optional_groups.py'
    ),
)
_FORBIDDEN_BOOTSTRAP_COMMANDS = (
    'python -m repo_path_bootstrap env',
    'python -m di_effect_tooling.repo.commands.env.manage_host_env',
    'python -m di_effect_tooling.repo.commands.env.install_requirements',
    'python -m di_effect_tooling.repo.host_env.control',
    'python -m di_effect_tooling.repo.host_env doctor',
    'python -m di_effect_tooling.repo.host_env apply',
    'python -m di_effect_tooling.repo.host_env python --ensure',
    'python -m di_effect_tooling.repo.requirements.control',
    'python -m di_effect_tooling.repo.requirements --group dev',
    'python -m di_effect_tooling.repo.requirements --group optional-pydantic2',
    'python -m di_effect_tooling.repo.requirements --group optional-pydantic2-governance',
    'python -m di_effect_tooling.repo.requirements --group optional-pydantic1',
    'di_effect_tooling.repo.host_env apply',
    'di_effect_tooling.repo.host_env python --ensure',
    'python -m di_effect_cli.doctor env install',
    'python -m di_effect_cli.doctor env python --ensure',
)
_FORBIDDEN_RUNTIME_HINT_COMMANDS = (
    'python -m di_effect_tooling.repo.commands.env.manage_host_env',
    'python -m di_effect_tooling.repo.commands.env.install_requirements',
    'python -m repo_path_bootstrap env',
    'python -m di_effect_tooling.repo.host_env.control',
    'python -m di_effect_tooling.repo.requirements.control',
)

# ============================================================================
# Tests
# ============================================================================


def test_active_bootstrap_surfaces_use_public_env_plane() -> None:
    for rel_path, snippets in _REQUIRED_SURFACE_SNIPPETS.items():
        text = (_REPO_ROOT / rel_path).read_text(encoding='utf-8')
        missing = [snippet for snippet in snippets if snippet not in text]
        assert missing == [], f'{rel_path.as_posix()}: missing {missing}'


def test_active_bootstrap_surfaces_do_not_advertise_internal_or_retired_bootstrap_forms() -> None:
    violations: List[str] = []
    for rel_path in _ACTIVE_SURFACES:
        for line_no, line in enumerate(
            (_REPO_ROOT / rel_path).read_text(encoding='utf-8').splitlines(),
            start=1,
        ):
            if any(token in line for token in _FORBIDDEN_BOOTSTRAP_COMMANDS):
                violations.append(f'{rel_path.as_posix()}:{line_no}: {line.strip()}')
    assert violations == []


def test_runtime_hints_use_public_env_commands() -> None:
    for rel_path, snippets in _REQUIRED_HINT_SSOT_SNIPPETS.items():
        text = (_REPO_ROOT / rel_path).read_text(encoding='utf-8')
        missing = [snippet for snippet in snippets if snippet not in text]
        assert missing == [], f'{rel_path.as_posix()}: missing {missing}'


def test_runtime_hints_do_not_import_removed_env_command_alias_layer() -> None:
    violations: List[str] = []
    for rel_path in _RUNTIME_HINT_FILES:
        text = (_REPO_ROOT / rel_path).read_text(encoding='utf-8')
        if 'di_effect_tooling.repo.host_env.runtime.commands' in text:
            violations.append(rel_path.as_posix())
    assert violations == []


def test_env_command_alias_layers_stay_removed() -> None:
    existing = [
        rel_path
        for rel_path in _REMOVED_ENV_COMMAND_ALIAS_FILES
        if (_REPO_ROOT / rel_path).exists()
    ]
    assert existing == []


def test_root_command_bootstraps_canonical_pixi_env_without_system_python_fallback() -> None:
    text = (_REPO_ROOT / 'di-effect').read_text(encoding='utf-8')

    assert '_DI_EFFECT_PYTHON="python3"' not in text
    assert 'pixi install --manifest-path "${DI_EFFECT_REPO_ROOT}/pixi.toml"' in text
    assert '.config/requirements/requirements-dev.lock' in text
    assert 'import di_effect_cli.doctor.runtime.app' in text
    assert 'ensure_host_env_python' in text
    assert 'DI_EFFECT_ALLOW_EXTERNAL_PYTHON' in text


def test_root_command_rejects_system_python_override_for_local_runs() -> None:
    env = dict(os.environ)
    env['DI_EFFECT_PYTHON'] = 'python3'
    env.pop('CI', None)
    env.pop('GITLAB_CI', None)
    env.pop('GITHUB_ACTIONS', None)
    env.pop('DI_EFFECT_ALLOW_EXTERNAL_PYTHON', None)

    result = run_command(
        [str(_REPO_ROOT / 'di-effect'), '--help'],
        cwd=_REPO_ROOT,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 126
    assert 'DI_EFFECT_PYTHON must point at the canonical pixi host env' in result.stderr


def test_runtime_hints_do_not_leak_bootstrap_or_internal_control_commands() -> None:
    violations: List[str] = []
    for rel_path in _RUNTIME_HINT_FILES:
        for line_no, line in enumerate(
            (_REPO_ROOT / rel_path).read_text(encoding='utf-8').splitlines(),
            start=1,
        ):
            if any(token in line for token in _FORBIDDEN_RUNTIME_HINT_COMMANDS):
                violations.append(f'{rel_path.as_posix()}:{line_no}: {line.strip()}')
    assert violations == []


def test_env_command_kernels_do_not_declare_export_noise() -> None:
    violations: List[str] = []
    for rel_path in _NO_EXPORT_NOISE_FILES:
        lines = (_REPO_ROOT / rel_path).read_text(encoding='utf-8').splitlines()
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')
    assert violations == []
