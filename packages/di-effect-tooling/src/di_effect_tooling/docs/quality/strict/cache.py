"""Strict quality audit cache helpers.

Responsibility: Fingerprint strict audit inputs and persist clean audit results.
Usage: Imported by strict audit CLI and policy preflight probes.
Boundary: Cache metadata and input fingerprinting only; audit execution stays in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
import time
from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.cli.runtime_support.cache as workflow_cache
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWN_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_SCOPE
from di_effect_tooling.repo.runtime.changed_scope.repo_state import compute_globbed_repo_state

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_STRICT_AUDITS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_STRICT_AUDITS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/strict_audits.json')
_CACHE_KEY_PREFIX = 'strict-audits'
_MARKDOWN_MODES = frozenset(('markdownlint', 'mdformat', 'vale'))
_PYTHON_SUFFIXES = frozenset(('.py', '.pyi'))
_MARKDOWN_SUFFIXES = frozenset(('.md',))
_TOOL_COMMANDS = {
    'ruff': ('ruff',),
    'markdownlint': ('npx',),
    'mdformat': (),
    'vale': ('vale',),
}
_ENV_FINGERPRINT_SOURCES = (
    '.config/requirements/requirements-dev.lock',
    '.config/requirements/requirements-dev.txt',
    'package-lock.json',
    'pyproject.toml',
)

# ============================================================================
# Public API
# ============================================================================


def resolve_strict_audit_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve strict-audit cache enablement."""
    return workflow_cache.resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def resolve_strict_audit_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve strict-audit cache path."""
    return workflow_cache.resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def load_strict_audit_cache(path: Optional[Path]) -> Dict[str, object]:
    """Load strict-audit cache entries."""
    return workflow_cache.load_cache_entries(path, expected_version=CACHE_VERSION)


def cache_key(modes: Sequence[str]) -> str:
    """Return the cache key for a selected strict-audit mode set."""
    return '{}:{}'.format(_CACHE_KEY_PREFIX, ','.join(_normalize_modes(modes)))


def cache_hit(
    entries: Optional[Mapping[str, object]], *, key: str, fingerprint: Optional[str]
) -> bool:
    """Return whether strict-audit cache contains a fresh clean result."""
    return workflow_cache.cache_entry_matches_fingerprint(entries or {}, key, fingerprint)


def compute_fingerprint(
    root: Path,
    *,
    modes: Sequence[str],
    ruff_config: str = str(QUALITY_STRICT_RUFF_CONFIG),
    markdownlint_config: str = str(QUALITY_STRICT_MARKDOWNLINT_CONFIG),
    mdformat_config: str = str(QUALITY_STRICT_MDFORMAT_CONFIG),
    vale_config: str = str(QUALITY_STRICT_VALE_CONFIG),
) -> Optional[str]:
    """Return a fingerprint for strict-audit inputs."""
    selected_modes = _normalize_modes(modes)
    tokens = ['strict-audits', CACHE_VERSION, *selected_modes]
    tokens.extend(_path_tokens(root, _ENV_FINGERPRINT_SOURCES))
    tokens.extend(
        _config_tokens(
            root, selected_modes, ruff_config, markdownlint_config, mdformat_config, vale_config
        )
    )
    tokens.extend(_tool_tokens(selected_modes))
    tokens.extend(_scope_tokens(root, selected_modes))
    return fingerprint_tokens(tokens)


def compute_repo_state(
    root: Path,
    *,
    modes: Sequence[str],
    ruff_config: str = str(QUALITY_STRICT_RUFF_CONFIG),
    markdownlint_config: str = str(QUALITY_STRICT_MARKDOWNLINT_CONFIG),
    mdformat_config: str = str(QUALITY_STRICT_MDFORMAT_CONFIG),
    vale_config: str = str(QUALITY_STRICT_VALE_CONFIG),
) -> Optional[Dict[str, str]]:
    """Return a cheap repo-state summary for strict-audit cache hits."""
    selected_modes = _normalize_modes(modes)
    state = compute_globbed_repo_state(
        root,
        path_globs=_repo_state_globs(selected_modes),
    )
    if state is None:
        return None
    runtime = fingerprint_tokens(
        (
            'strict-audits-runtime',
            str(CACHE_VERSION),
            *selected_modes,
            *_path_tokens(root, _ENV_FINGERPRINT_SOURCES),
            *_config_tokens(
                root,
                selected_modes,
                ruff_config,
                markdownlint_config,
                mdformat_config,
                vale_config,
            ),
            *_tool_tokens(selected_modes),
        )
    )
    if not runtime:
        return None
    return {**state, 'runtime': runtime}


def update_strict_audit_cache(
    *,
    cache_path: Optional[Path],
    cache_entries: Optional[Dict[str, object]],
    key: str,
    fingerprint: Optional[str],
    extra: Optional[Mapping[str, object]] = None,
) -> None:
    """Persist a clean strict-audit fingerprint."""
    entry_extra: Dict[str, object] = {'timestamp': int(time.time())}
    if extra:
        entry_extra.update(dict(extra))
    workflow_cache.save_cache_fingerprint(
        path=cache_path,
        entries=cache_entries,
        key=key,
        fingerprint=fingerprint,
        version=CACHE_VERSION,
        extra=entry_extra,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_modes(modes: Sequence[str]) -> Tuple[str, ...]:
    selected = []
    raw_values = modes or QUALITY_STRICT_AUDIT_MODES
    for value in raw_values:
        for token in str(value or '').split(','):
            normalized = token.strip().lower()
            if normalized and normalized not in selected:
                selected.append(normalized)
    return tuple(selected or QUALITY_STRICT_AUDIT_MODES)


def _config_tokens(
    root: Path,
    modes: Sequence[str],
    ruff_config: str,
    markdownlint_config: str,
    mdformat_config: str,
    vale_config: str,
) -> Tuple[str, ...]:
    config_paths = []
    if 'ruff' in modes:
        config_paths.append(ruff_config)
    if 'markdownlint' in modes:
        config_paths.append(markdownlint_config)
    if 'mdformat' in modes:
        config_paths.append(mdformat_config)
    if 'vale' in modes:
        config_paths.append(vale_config)
    return _path_tokens(root, config_paths)


def _tool_tokens(modes: Sequence[str]) -> Tuple[str, ...]:
    tokens = []
    for mode in modes:
        for command in _TOOL_COMMANDS.get(mode, ()):
            resolved = shutil.which(command)
            if resolved is None:
                tokens.append(f'tool:{command}:missing')
                continue
            token = path_stat_token(Path(resolved), label=f'tool:{command}')
            tokens.append(token or f'tool:{command}:unavailable')
    return tuple(tokens)


def _scope_tokens(root: Path, modes: Sequence[str]) -> Tuple[str, ...]:
    tokens = []
    if 'ruff' in modes:
        tokens.extend(
            _scoped_file_tokens(root, QUALITY_STRICT_RUFF_SCOPE, suffixes=_PYTHON_SUFFIXES)
        )
    if bool(set(modes) & _MARKDOWN_MODES):
        tokens.extend(
            _scoped_file_tokens(root, QUALITY_STRICT_MARKDOWN_SCOPE, suffixes=_MARKDOWN_SUFFIXES)
        )
        if 'vale' in modes:
            tokens.extend(
                _scoped_file_tokens(root, QUALITY_STRICT_VALE_SCOPE, suffixes=_MARKDOWN_SUFFIXES)
            )
    return tuple(tokens)


def _repo_state_globs(modes: Sequence[str]) -> Tuple[str, ...]:
    globs = []
    if 'ruff' in modes:
        globs.extend(('**/*.py', '**/*.pyi'))
    if bool(set(modes) & _MARKDOWN_MODES):
        globs.append('**/*.md')
    return tuple(globs or ('**',))


def _scoped_file_tokens(
    root: Path, scope: Sequence[str], *, suffixes: Iterable[str]
) -> Tuple[str, ...]:
    suffix_set = frozenset(suffix.lower() for suffix in suffixes)
    tokens = []
    for raw_path in scope:
        raw = Path(str(raw_path))
        resolved = raw if raw.is_absolute() else root / raw
        tokens.append(f'scope:{raw.as_posix()}')
        for candidate in _iter_scope_files(resolved, suffixes=suffix_set):
            token = path_stat_token(candidate)
            if token is not None:
                tokens.append(token)
    return tuple(tokens)


def _iter_scope_files(path: Path, *, suffixes: FrozenSet[str]) -> Tuple[Path, ...]:
    if path.is_file():
        return (path,) if path.suffix.lower() in suffixes else ()
    if not path.is_dir():
        return ()
    return tuple(
        candidate
        for candidate in sorted(path.rglob('*'))
        if candidate.is_file() and candidate.suffix.lower() in suffixes
    )


def _path_tokens(root: Path, paths: Iterable[str]) -> Tuple[str, ...]:
    tokens = []
    for raw_path in paths:
        path = Path(str(raw_path))
        resolved = path if path.is_absolute() else root / path
        token = path_stat_token(resolved, label=path.as_posix())
        if token is not None:
            tokens.append(token)
    return tuple(tokens)
