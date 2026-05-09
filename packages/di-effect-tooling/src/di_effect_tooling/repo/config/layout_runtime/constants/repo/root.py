"""Repo-root and config-root layout constants.

Responsibility: own fixed root/config paths used by config-layout checks.
Usage: import from config layout root checks and changed-scope orchestration.
Boundary: root path constants only; env/tool/artifact constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
ROOT_PIXI_MANIFEST = Path('pixi.toml')
ROOT_PIXI_LOCK = Path('pixi.lock')
CONFIG_ROOT = Path('.config')
TOOLING_CONDA_DIR = Path('.config/tooling/conda')
IDE_PYCHARM_DIR = Path('.config/ide/pycharm')
DEPRECATED_IDE_MODULE = IDE_PYCHARM_DIR / 'di-effect.iml'
DEPRECATED_PRE_COMMIT = Path('.config/lint/pre-commit-config.yaml')
