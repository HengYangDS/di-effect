"""Repository layout specification helpers.

Responsibility: Provide an overridable view of repo layout directory names.
Usage: Call load_repo_layout() or RepoLayout.from_overrides(...).
Boundary: No implicit IO at import time.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.repo.layout import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout import CACHE_DIRNAME
from di_effect_tooling.repo.layout import CONFIG_DIRNAME
from di_effect_tooling.repo.layout import DATA_DIRNAME
from di_effect_tooling.repo.layout import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout import HYPOTHESIS_DIRNAME
from di_effect_tooling.repo.layout import PLUGINS_DIRNAME
from di_effect_tooling.repo.layout import PYCACHE_DIRNAME
from di_effect_tooling.repo.layout import REPORTS_DIRNAME
from di_effect_tooling.repo.layout import TMP_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.layout import VENV_DIRNAME
from di_effect_tooling.repo.layout_config import load_layout_overrides

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RepoLayout',
    'load_repo_layout',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULTS = {
    'var_dirname': VAR_DIRNAME,
    'cache_dirname': CACHE_DIRNAME,
    'venv_dirname': VENV_DIRNAME,
    'pycache_dirname': PYCACHE_DIRNAME,
    'hypothesis_dirname': HYPOTHESIS_DIRNAME,
    'artifacts_dirname': ARTIFACTS_DIRNAME,
    'benchmarks_dirname': BENCHMARKS_DIRNAME,
    'data_dirname': DATA_DIRNAME,
    'evidence_dirname': EVIDENCE_DIRNAME,
    'reports_dirname': REPORTS_DIRNAME,
    'tmp_dirname': TMP_DIRNAME,
    'tools_state_dirname': TOOLS_STATE_DIRNAME,
    'config_dirname': CONFIG_DIRNAME,
    'plugins_dirname': PLUGINS_DIRNAME,
}

_LAYOUT_KEYS = tuple(_DEFAULTS)

# ============================================================================
# Public API
# ============================================================================


class RepoLayout(object):
    """Configurable repo layout directory names."""

    __slots__ = _LAYOUT_KEYS

    def __init__(  # noqa: PLR0913
        self,
        *,
        var_dirname: str = VAR_DIRNAME,
        cache_dirname: str = CACHE_DIRNAME,
        venv_dirname: str = VENV_DIRNAME,
        pycache_dirname: str = PYCACHE_DIRNAME,
        hypothesis_dirname: str = HYPOTHESIS_DIRNAME,
        artifacts_dirname: str = ARTIFACTS_DIRNAME,
        benchmarks_dirname: str = BENCHMARKS_DIRNAME,
        data_dirname: str = DATA_DIRNAME,
        evidence_dirname: str = EVIDENCE_DIRNAME,
        reports_dirname: str = REPORTS_DIRNAME,
        tmp_dirname: str = TMP_DIRNAME,
        tools_state_dirname: str = TOOLS_STATE_DIRNAME,
        config_dirname: str = CONFIG_DIRNAME,
        plugins_dirname: str = PLUGINS_DIRNAME,
    ) -> None:
        """Initialize layout directory names.

        Args:
            var_dirname (str): Var directory name.
            cache_dirname (str): Cache directory name.
            venv_dirname (str): Virtual environment directory name.
            pycache_dirname (str): Pycache directory name.
            hypothesis_dirname (str): Hypothesis cache directory name.
            artifacts_dirname (str): Artifacts directory name.
            benchmarks_dirname (str): Benchmarks directory name.
            data_dirname (str): Data directory name.
            evidence_dirname (str): Evidence directory name.
            reports_dirname (str): Reports directory name.
            tmp_dirname (str): Temporary directory name.
            tools_state_dirname (str): Tools state directory name.
            config_dirname (str): Config directory name.
            plugins_dirname (str): Plugins directory name.
        """
        self.var_dirname = var_dirname
        self.cache_dirname = cache_dirname
        self.venv_dirname = venv_dirname
        self.pycache_dirname = pycache_dirname
        self.hypothesis_dirname = hypothesis_dirname
        self.artifacts_dirname = artifacts_dirname
        self.benchmarks_dirname = benchmarks_dirname
        self.data_dirname = data_dirname
        self.evidence_dirname = evidence_dirname
        self.reports_dirname = reports_dirname
        self.tmp_dirname = tmp_dirname
        self.tools_state_dirname = tools_state_dirname
        self.config_dirname = config_dirname
        self.plugins_dirname = plugins_dirname

    @classmethod
    def from_overrides(cls, overrides: Optional[Mapping[str, str]] = None) -> 'RepoLayout':
        """Build a layout from optional overrides.

        Args:
            overrides (Optional[Mapping[str, str]]): Layout override mapping.

        Returns:
            RepoLayout: Resolved layout object.
        """
        merged = dict(_DEFAULTS)
        if overrides:
            _validate_overrides(overrides)
            merged.update(overrides)
        return cls(**merged)

    def to_mapping(self) -> Dict[str, str]:
        """Return the layout mapping.

        Returns:
            Dict[str, str]: Layout mapping.
        """
        return {key: getattr(self, key) for key in _LAYOUT_KEYS}


def load_repo_layout(
    path: Optional[Path] = None,
    *,
    root: Optional[Path] = None,
) -> RepoLayout:
    """Load repo layout overrides and return a layout object.

    Args:
        path (Optional[Path]): Override path for layout config.
        root (Optional[Path]): Repository root for resolving defaults.

    Returns:
        RepoLayout: Resolved layout object.
    """
    overrides = load_layout_overrides(path, root=root)
    return RepoLayout.from_overrides(overrides)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_overrides(overrides: Mapping[str, str]) -> None:
    """Validate layout override keys.

    Args:
        overrides (Mapping[str, str]): Layout override mapping.

    Raises:
        ConfigError: If an override key is unknown.
    """
    for key in overrides:
        if key not in _DEFAULTS:
            raise ConfigError('Unknown layout override key', key=key)
