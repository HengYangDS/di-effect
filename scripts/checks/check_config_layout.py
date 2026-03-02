"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.lint.paths import BANDIT_CONFIG
from di_effect_tooling.lint.paths import CODESPELL_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_STRICT_CONFIG
from di_effect_tooling.lint.paths import IMPORT_LINTER_CONFIG
from di_effect_tooling.lint.paths import LINT_DIR
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.paths import MDFORMAT_CONFIG
from di_effect_tooling.lint.paths import MERMAID_CONFIG
from di_effect_tooling.lint.paths import VALE_CONFIG
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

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
LINT_ALLOWED_FILES = {
    'README.md',
}
LINT_ALLOWED_DIRS = {
    'markdown',
    'prose',
    'python',
    'yaml',
    'toml',
}
LINT_ALLOWED_SUBDIR_FILES = {
    'python': {
        'README.md',
        'bandit.toml',
        'import-linter.ini',
        'docstr-coverage.yaml',
        'docstr-coverage-strict.yaml',
    },
    'markdown': {
        'README.md',
        '.markdownlint-cli2.yaml',
        'mdformat.toml',
        'mermaid.json',
    },
    'prose': {
        'README.md',
        'codespell.ini',
        'vale.ini',
    },
    'yaml': {
        'README.md',
        'yamllint.yaml',
        'spectral.yaml',
    },
    'toml': {
        'README.md',
        'taplo.toml',
    },
}
LINT_REQUIRED_FILES = [
    BANDIT_CONFIG,
    IMPORT_LINTER_CONFIG,
    DOCSTR_COVERAGE_CONFIG,
    DOCSTR_COVERAGE_STRICT_CONFIG,
    VALE_CONFIG,
    CODESPELL_CONFIG,
    MARKDOWNLINT_CONFIG,
    MERMAID_CONFIG,
    MDFORMAT_CONFIG,
]
LINT_FORBIDDEN_PATHS = [
    LINT_DIR / 'markdown.markdownlint-cli2.yaml',
    LINT_DIR / 'markdownlint-cli2.yaml',
    LINT_DIR / 'md.markdownlint-cli2.yaml',
    LINT_DIR / '.markdownlint-cli2.yaml',
    LINT_DIR / '.markdownlint-cli2.jsonc',
    LINT_DIR / 'markdownlint-cli2.jsonc',
    LINT_DIR / 'md.markdownlint-cli2.jsonc',
    LINT_DIR / 'markdown.markdownlint-cli2.jsonc',
    LINT_DIR / '.mdformat.toml',
    LINT_DIR / 'mdformat.toml',
    LINT_DIR / 'mermaid.json',
    LINT_DIR / 'markdown.md',
    LINT_DIR / 'prose.md',
    LINT_DIR / 'python.md',
    LINT_DIR / 'prose-codespell.ini',
    LINT_DIR / 'prose-vale.ini',
    LINT_DIR / 'python-bandit.toml',
    LINT_DIR / 'python-import-linter.ini',
    LINT_DIR / 'python-docstr-coverage.yaml',
    LINT_DIR / 'python-docstr-coverage-strict.yaml',
]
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
    """Check required root-level config files."""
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
    """Check entries under the .config root."""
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
    """Check runtime env template layout."""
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
    """Check for deprecated IDE module templates."""
    if (root / DEPRECATED_IDE_MODULE).exists():
        return [
            'Deprecated PyCharm module template still exists: .config/ide/pycharm/di-effect.iml'
        ]
    return []


def _check_lint_baselines(root: Path) -> list:
    """Check that lint baselines live under rules/lint/baselines."""
    issues = []
    lint_dir = root / LINT_DIR
    if lint_dir.is_dir():
        for path in iter_paths_by_glob(lint_dir, [LINT_BASELINE_PATTERN]):
            rel_path = path.relative_to(root)
            issues.append(f'Lint baselines must live in rules/lint/baselines: {rel_path}')
    return issues


def _check_lint_layout(root: Path) -> list:
    """Check lint directory layout and required files."""
    issues = []
    lint_root = root / LINT_DIR
    if not lint_root.exists():
        issues.append('Missing lint config root: .config/lint')
        return issues

    issues.extend(_check_lint_root_entries(root, lint_root))
    issues.extend(_check_lint_required_files(root))
    issues.extend(_check_lint_forbidden_paths(root))
    return issues


def _check_lint_root_entries(root: Path, lint_root: Path) -> list:
    """Check lint root entries against allowed lists."""
    issues = []
    for entry in lint_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in LINT_ALLOWED_DIRS:
                issues.append(f'Unexpected lint subdirectory: {rel}')
                continue
            issues.extend(_check_lint_subdir(root, entry))
            continue
        if entry.is_file() and entry.name not in LINT_ALLOWED_FILES:
            issues.append(f'Unexpected lint file: {rel}')
    return issues


def _check_lint_subdir(root: Path, lint_dir: Path) -> list:
    """Check lint subdirectory contents against allowed lists."""
    issues = []
    allowed = LINT_ALLOWED_SUBDIR_FILES.get(lint_dir.name, set())
    for entry in lint_dir.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            issues.append(f'Unexpected lint nested directory: {rel}')
            continue
        if entry.is_file() and entry.name not in allowed:
            issues.append(f'Unexpected lint file: {rel}')
    missing = sorted(name for name in allowed if not (lint_dir / name).exists())
    for name in missing:
        rel = (lint_dir / name).relative_to(root).as_posix()
        issues.append(f'Missing lint config: {rel}')
    return issues


def _check_lint_required_files(root: Path) -> list:
    """Check that required lint config files exist."""
    issues = []
    for rel_path in LINT_REQUIRED_FILES:
        if not (root / rel_path).is_file():
            issues.append(f'Missing lint config: {rel_path.as_posix()}')
    return issues


def _check_lint_forbidden_paths(root: Path) -> list:
    """Check for deprecated lint config paths."""
    issues = []
    for rel_path in LINT_FORBIDDEN_PATHS:
        if (root / rel_path).exists():
            issues.append(f'Deprecated lint path still exists: {rel_path.as_posix()}')
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run config layout checks and report violations.

    Returns:
        int: Exit code.
    """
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
            'Keep runtime templates in .config/env, tooling envs in .config/tooling, and lint configs under'
            ' .config/lint/{python,markdown,prose} with the approved filenames.'
        )
        return 1

    emit_line('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
