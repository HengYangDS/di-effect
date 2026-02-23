"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
LEGACY_PRE_COMMIT = Path('.config/lint/pre-commit-config.yaml')
TOOLING_CONDA_ENV = Path('.config/tooling/conda/environment.yml')
RUNTIME_ENV_DIR = Path('.config/env')
RUNTIME_CONDA_DIR = RUNTIME_ENV_DIR / 'conda'
RUNTIME_ENV_FILENAME = 'environment.yml'
CONFIG_LINT_DIR = Path('.config/lint')
LINT_BASELINE_PATTERN = '*-baseline.json'
IDE_PYCHARM_DIR = Path('.config/ide/pycharm')
LEGACY_IDE_MODULE = IDE_PYCHARM_DIR / 'di-effect.iml'

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    issues = []

    if not (root / ROOT_PRE_COMMIT).is_file():
        issues.append('Missing root pre-commit config: .pre-commit-config.yaml')

    if (root / LEGACY_PRE_COMMIT).exists():
        issues.append('Legacy pre-commit config still exists: .config/lint/pre-commit-config.yaml')

    if not (root / TOOLING_CONDA_ENV).is_file():
        issues.append('Missing tooling conda env file: .config/tooling/conda/environment.yml')

    if (root / RUNTIME_CONDA_DIR).exists():
        issues.append('Runtime env templates must not include conda: .config/env/conda')

    env_dir = root / RUNTIME_ENV_DIR
    if env_dir.is_dir():
        for path in env_dir.rglob(RUNTIME_ENV_FILENAME):
            rel_path = path.relative_to(root)
            issues.append(
                f'Runtime env templates must not include {RUNTIME_ENV_FILENAME}: {rel_path}'
            )

    if (root / LEGACY_IDE_MODULE).exists():
        issues.append('Legacy PyCharm module template still exists: .config/ide/pycharm/di-effect.iml')

    lint_dir = root / CONFIG_LINT_DIR
    if lint_dir.is_dir():
        for path in lint_dir.rglob(LINT_BASELINE_PATTERN):
            rel_path = path.relative_to(root)
            issues.append(f'Lint baselines must live in rules/lint/baselines: {rel_path}')

    if issues:
        print('Config layout violations detected:')
        for issue in issues:
            print(f'- {issue}')
        print('Keep runtime templates in .config/env and tooling envs in .config/tooling.')
        return 1

    print('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
