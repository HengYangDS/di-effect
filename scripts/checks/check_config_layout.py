"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._lint_paths import BANDIT_CONFIG
from scripts._shared._lint_paths import DOCSTR_COVERAGE_CONFIG
from scripts._shared._lint_paths import IMPORT_LINTER_CONFIG
from scripts._shared._lint_paths import LINT_DIR
from scripts._shared._lint_paths import LINT_MARKDOWN_DIR
from scripts._shared._lint_paths import LINT_PROSE_DIR
from scripts._shared._lint_paths import LINT_PYTHON_DIR
from scripts._shared._lint_paths import MARKDOWNLINT_CONFIG
from scripts._shared._lint_paths import MDFORMAT_CONFIG
from scripts._shared._lint_paths import MERMAID_CONFIG
from scripts._shared._lint_paths import VALE_CONFIG
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
DEPRECATED_PRE_COMMIT = Path('.config/lint/pre-commit-config.yaml')
CONFIG_ROOT = Path('.config')
TOOLING_CONDA_ENV = Path('.config/tooling/conda/environment.yml')
RUNTIME_ENV_DIR = Path('.config/env')
RUNTIME_CONDA_DIR = RUNTIME_ENV_DIR / 'conda'
RUNTIME_ENV_FILENAME = 'environment.yml'
LINT_BASELINE_PATTERN = '*-baseline.json'
IDE_PYCHARM_DIR = Path('.config/ide/pycharm')
DEPRECATED_IDE_MODULE = IDE_PYCHARM_DIR / 'di-effect.iml'
LINT_ALLOWED_FILES = {'README.md'}
LINT_ALLOWED_DIRS = {LINT_MARKDOWN_DIR.name, LINT_PROSE_DIR.name, LINT_PYTHON_DIR.name}
LINT_REQUIRED_FILES = [
    BANDIT_CONFIG,
    IMPORT_LINTER_CONFIG,
    DOCSTR_COVERAGE_CONFIG,
    VALE_CONFIG,
    MARKDOWNLINT_CONFIG,
    MERMAID_CONFIG,
    MDFORMAT_CONFIG,
]
LINT_FORBIDDEN_PATHS = [
    LINT_DIR / 'bandit.toml',
    LINT_DIR / 'docstr-coverage.yaml',
    LINT_DIR / 'import-linter',
    LINT_DIR / 'vale.ini',
    LINT_PROSE_DIR / 'vale',
]
LINT_FLAT_DIRS = [LINT_PYTHON_DIR, LINT_PROSE_DIR, LINT_MARKDOWN_DIR]
CONFIG_ALLOWED_DIRS = {
    'ci',
    'env',
    'ide',
    'lint',
    'requirements',
    'tooling',
}
CONFIG_ALLOWED_FILES = {'README.md'}

# ============================================================================
# Helpers
# ============================================================================


def _check_root_files(root: Path) -> list:
    issues = []
    if not (root / ROOT_PRE_COMMIT).is_file():
        issues.append('Missing root pre-commit config: .pre-commit-config.yaml')
    if (root / DEPRECATED_PRE_COMMIT).exists():
        issues.append(
            'Deprecated pre-commit config still exists: .config/lint/pre-commit-config.yaml'
        )
    if not (root / TOOLING_CONDA_ENV).is_file():
        issues.append('Missing tooling conda env file: .config/tooling/conda/environment.yml')
    return issues


def _check_config_root_entries(root: Path) -> list:
    issues = []
    config_root = root / CONFIG_ROOT
    if not config_root.is_dir():
        issues.append('Missing config root directory: .config')
        return issues
    for entry in config_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in CONFIG_ALLOWED_DIRS:
                issues.append(f'Unexpected config directory: {rel}')
            continue
        if entry.is_file() and entry.name not in CONFIG_ALLOWED_FILES:
            issues.append(f'Unexpected config file: {rel}')
    return issues


def _check_runtime_env(root: Path) -> list:
    issues = []
    if (root / RUNTIME_CONDA_DIR).exists():
        issues.append('Runtime env templates must not include conda: .config/env/conda')

    env_dir = root / RUNTIME_ENV_DIR
    if env_dir.is_dir():
        for path in iter_paths_by_glob(env_dir, [RUNTIME_ENV_FILENAME]):
            rel_path = path.relative_to(root)
            issues.append(
                f'Runtime env templates must not include {RUNTIME_ENV_FILENAME}: {rel_path}'
            )
    return issues


def _check_deprecated_ide_module(root: Path) -> list:
    if (root / DEPRECATED_IDE_MODULE).exists():
        return [
            'Deprecated PyCharm module template still exists: .config/ide/pycharm/di-effect.iml'
        ]
    return []


def _check_lint_baselines(root: Path) -> list:
    issues = []
    lint_dir = root / LINT_DIR
    if lint_dir.is_dir():
        for path in iter_paths_by_glob(lint_dir, [LINT_BASELINE_PATTERN]):
            rel_path = path.relative_to(root)
            issues.append(f'Lint baselines must live in rules/lint/baselines: {rel_path}')
    return issues


def _check_lint_layout(root: Path) -> list:
    issues = []
    lint_root = root / LINT_DIR
    if not lint_root.exists():
        issues.append('Missing lint config root: .config/lint')
        return issues

    issues.extend(_check_lint_root_entries(root, lint_root))
    issues.extend(_check_lint_required_files(root))
    issues.extend(_check_lint_forbidden_paths(root))
    issues.extend(_check_lint_flat_dirs(root))

    return issues


def _check_lint_root_entries(root: Path, lint_root: Path) -> list:
    issues = []
    for entry in lint_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in LINT_ALLOWED_DIRS:
                issues.append(f'Unexpected lint subdirectory: {rel}')
            continue
        if entry.is_file() and entry.name not in LINT_ALLOWED_FILES:
            issues.append(f'Unexpected lint file: {rel}')
    return issues


def _check_lint_required_files(root: Path) -> list:
    issues = []
    for rel_path in LINT_REQUIRED_FILES:
        if not (root / rel_path).is_file():
            issues.append(f'Missing lint config: {rel_path.as_posix()}')
    return issues


def _check_lint_forbidden_paths(root: Path) -> list:
    issues = []
    for rel_path in LINT_FORBIDDEN_PATHS:
        if (root / rel_path).exists():
            issues.append(f'Deprecated lint path still exists: {rel_path.as_posix()}')
    return issues


def _check_lint_flat_dirs(root: Path) -> list:
    issues = []
    for rel_dir in LINT_FLAT_DIRS:
        parent = root / rel_dir
        if not parent.is_dir():
            continue
        for entry in parent.iterdir():
            if entry.is_dir():
                issues.append(
                    f'Lint configs must be flat (no subdirs): {entry.relative_to(root).as_posix()}'
                )
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    issues = []
    issues.extend(_check_root_files(root))
    issues.extend(_check_config_root_entries(root))
    issues.extend(_check_runtime_env(root))
    issues.extend(_check_deprecated_ide_module(root))
    issues.extend(_check_lint_baselines(root))
    issues.extend(_check_lint_layout(root))

    if issues:
        emit_line('Config layout violations detected:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line(
            'Keep runtime templates in .config/env, tooling envs in .config/tooling, and lint configs flat'
            ' under .config/lint/{python,markdown,prose}.'
        )
        return 1

    emit_line('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
