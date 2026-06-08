"""Strict quality audit cache helpers.

Responsibility: Fingerprint strict audit inputs and persist clean audit results.
Usage: Imported by strict audit CLI and policy preflight probes.
Boundary: Cache metadata and input fingerprinting only; audit execution stays in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import time
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import di_effect_tooling.cli.runtime.cache as workflow_cache
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem_stats import path_stat_token
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWN_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT,
)
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE,
)
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_SCOPE
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root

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
    'ruff-advisory': ('ruff',),
    'ruff-ignored-advisory': ('ruff',),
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


@dataclass(frozen=True)
class RuffAdvisoryCacheInputs:
    """Runtime options that identify one strict Ruff advisory lane."""

    rules: Sequence[str]
    output_file: str | None
    summary_output_file: str | None


def resolve_strict_audit_cache_enabled(value: bool | None) -> bool:
    """Resolve strict-audit cache enablement."""
    return workflow_cache.resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def resolve_strict_audit_cache_path(
    root: Path,
    value: str | None,
    *,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Resolve strict-audit cache path."""
    raw_value = str(value or '').strip()
    if raw_value:
        return _resolve_cache_override(root, raw_value)
    if env is not None:
        raw_env = str(env.get(CACHE_PATH_ENV, '') or '').strip()
        if raw_env:
            return _resolve_cache_override(root, raw_env)
        return _default_strict_audit_cache_path(root)
    raw_env = str(os.environ.get(CACHE_PATH_ENV, '') or '').strip()
    if raw_env:
        return _resolve_cache_override(root, raw_env)
    return _default_strict_audit_cache_path(root)


def load_strict_audit_cache(path: Path | None) -> dict[str, object]:
    """Load strict-audit cache entries."""
    return workflow_cache.load_cache_entries(path, expected_version=CACHE_VERSION)


def cache_key(modes: Sequence[str]) -> str:
    """Return the cache key for a selected strict-audit mode set."""
    return '{}:{}'.format(_CACHE_KEY_PREFIX, ','.join(_normalize_modes(modes)))


def compute_fingerprint(
    root: Path,
    *,
    modes: Sequence[str],
    ruff_config: str = str(QUALITY_STRICT_RUFF_CONFIG),
    ruff_output_file: str | None = None,
    ruff_advisory: RuffAdvisoryCacheInputs | None = None,
    ruff_ignored_advisory: RuffAdvisoryCacheInputs | None = None,
    markdownlint_config: str = str(QUALITY_STRICT_MARKDOWNLINT_CONFIG),
    mdformat_config: str = str(QUALITY_STRICT_MDFORMAT_CONFIG),
    vale_config: str = str(QUALITY_STRICT_VALE_CONFIG),
) -> str | None:
    """Return a fingerprint for strict-audit inputs."""
    selected_modes = _normalize_modes(modes)
    ruff_advisory_inputs = _resolve_ruff_advisory_inputs(
        ruff_advisory,
        default=_DEFAULT_RUFF_ADVISORY_CACHE_INPUTS,
    )
    ruff_ignored_advisory_inputs = _resolve_ruff_advisory_inputs(
        ruff_ignored_advisory,
        default=_DEFAULT_RUFF_IGNORED_ADVISORY_CACHE_INPUTS,
    )
    tokens = ['strict-audits', CACHE_VERSION, *selected_modes]
    tokens.extend(_repo_content_path_tokens(root, _ENV_FINGERPRINT_SOURCES))
    tokens.extend(
        _config_tokens(
            root, selected_modes, ruff_config, markdownlint_config, mdformat_config, vale_config
        )
    )
    tokens.extend(
        _runtime_option_tokens(
            selected_modes,
            ruff_output_file=ruff_output_file,
            ruff_advisory=ruff_advisory_inputs,
            ruff_ignored_advisory=ruff_ignored_advisory_inputs,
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
    ruff_output_file: str | None = None,
    ruff_advisory: RuffAdvisoryCacheInputs | None = None,
    ruff_ignored_advisory: RuffAdvisoryCacheInputs | None = None,
    markdownlint_config: str = str(QUALITY_STRICT_MARKDOWNLINT_CONFIG),
    mdformat_config: str = str(QUALITY_STRICT_MDFORMAT_CONFIG),
    vale_config: str = str(QUALITY_STRICT_VALE_CONFIG),
) -> dict[str, str] | None:
    """Return a cheap repo-state summary for strict-audit cache hits."""
    selected_modes = _normalize_modes(modes)
    ruff_advisory_inputs = _resolve_ruff_advisory_inputs(
        ruff_advisory,
        default=_DEFAULT_RUFF_ADVISORY_CACHE_INPUTS,
    )
    ruff_ignored_advisory_inputs = _resolve_ruff_advisory_inputs(
        ruff_ignored_advisory,
        default=_DEFAULT_RUFF_IGNORED_ADVISORY_CACHE_INPUTS,
    )
    state = repo_state_scope(selected_modes).compute(root)
    if state is None:
        return None
    runtime = fingerprint_tokens(
        (
            'strict-audits-runtime',
            str(CACHE_VERSION),
            *selected_modes,
            *_repo_content_path_tokens(root, _ENV_FINGERPRINT_SOURCES),
            *_runtime_config_tokens(
                root,
                selected_modes,
                ruff_config,
                markdownlint_config,
                mdformat_config,
                vale_config,
            ),
            *_runtime_option_tokens(
                selected_modes,
                ruff_output_file=ruff_output_file,
                ruff_advisory=ruff_advisory_inputs,
                ruff_ignored_advisory=ruff_ignored_advisory_inputs,
            ),
            *_tool_tokens(selected_modes),
        )
    )
    if not runtime:
        return None
    return {**state, 'runtime': runtime}


def repo_state_scope(modes: Sequence[str]) -> RepoStateScope:
    """Return the repo-state scope for selected strict-audit modes."""
    return RepoStateScope(path_globs=_repo_state_globs(_normalize_modes(modes)))


def update_strict_audit_cache(
    *,
    cache_path: Path | None,
    cache_entries: dict[str, object] | None,
    key: str,
    fingerprint: str | None,
    extra: Mapping[str, object] | None = None,
) -> None:
    """Persist a clean strict-audit fingerprint."""
    entry_extra: dict[str, object] = {'timestamp': int(time.time())}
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


def _normalize_modes(modes: Sequence[str]) -> tuple[str, ...]:
    selected = []
    raw_values = modes or QUALITY_STRICT_AUDIT_MODES
    for value in raw_values:
        for token in str(value or '').split(','):
            normalized = token.strip().lower()
            if normalized and normalized not in selected:
                selected.append(normalized)
    return tuple(selected or QUALITY_STRICT_AUDIT_MODES)


def _default_strict_audit_cache_path(root: Path) -> Path:
    """Return the shared default strict-audit cache path for this checkout family."""
    return (resolve_primary_checkout_root(root) / DEFAULT_CACHE_PATH).resolve()


def _config_tokens(
    root: Path,
    modes: Sequence[str],
    ruff_config: str,
    markdownlint_config: str,
    mdformat_config: str,
    vale_config: str,
) -> tuple[str, ...]:
    config_paths = []
    if _has_ruff_mode(modes):
        config_paths.append(ruff_config)
    if 'markdownlint' in modes:
        config_paths.append(markdownlint_config)
    if 'mdformat' in modes:
        config_paths.append(mdformat_config)
    if 'vale' in modes:
        config_paths.append(vale_config)
    return _repo_content_path_tokens(root, config_paths)


def _runtime_config_tokens(
    root: Path,
    modes: Sequence[str],
    ruff_config: str,
    markdownlint_config: str,
    mdformat_config: str,
    vale_config: str,
) -> tuple[str, ...]:
    config_paths = []
    if _has_ruff_mode(modes):
        config_paths.append(ruff_config)
    if 'markdownlint' in modes:
        config_paths.append(markdownlint_config)
    if 'mdformat' in modes:
        config_paths.append(mdformat_config)
    if 'vale' in modes:
        config_paths.append(vale_config)
    return _repo_content_path_tokens(root, config_paths)


def _runtime_option_tokens(
    modes: Sequence[str],
    *,
    ruff_output_file: str | None,
    ruff_advisory: RuffAdvisoryCacheInputs,
    ruff_ignored_advisory: RuffAdvisoryCacheInputs,
) -> tuple[str, ...]:
    tokens = []
    if 'ruff' in modes:
        token = str(ruff_output_file or '').strip()
        tokens.append(f'ruff-output-file:{token}' if token else 'ruff-output-file:none')
    if 'ruff-advisory' in modes:
        output_token = str(ruff_advisory.output_file or '').strip()
        tokens.append(
            f'ruff-advisory-output-file:{output_token}'
            if output_token
            else 'ruff-advisory-output-file:none'
        )
        summary_output_token = str(ruff_advisory.summary_output_file or '').strip()
        tokens.append(
            f'ruff-advisory-summary-output-file:{summary_output_token}'
            if summary_output_token
            else 'ruff-advisory-summary-output-file:none'
        )
        rules = _normalize_rule_tokens(ruff_advisory.rules)
        tokens.append('ruff-advisory-rules:{}'.format(','.join(rules) if rules else 'none'))
        tokens.append(
            _budget_total_token(
                'ruff-advisory-budget-total',
                QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL,
            )
        )
        tokens.append(
            _budget_rows_token(
                'ruff-advisory-budget-by-rule',
                QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE,
            )
        )
        tokens.append(
            _budget_rows_token(
                'ruff-advisory-budget-by-path-root',
                QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT,
            )
        )
    if 'ruff-ignored-advisory' in modes:
        output_token = str(ruff_ignored_advisory.output_file or '').strip()
        tokens.append(
            f'ruff-ignored-advisory-output-file:{output_token}'
            if output_token
            else 'ruff-ignored-advisory-output-file:none'
        )
        summary_output_token = str(ruff_ignored_advisory.summary_output_file or '').strip()
        tokens.append(
            f'ruff-ignored-advisory-summary-output-file:{summary_output_token}'
            if summary_output_token
            else 'ruff-ignored-advisory-summary-output-file:none'
        )
        rules = _normalize_rule_tokens(ruff_ignored_advisory.rules)
        tokens.append('ruff-ignored-advisory-rules:{}'.format(','.join(rules) if rules else 'none'))
        tokens.append(
            _budget_total_token(
                'ruff-ignored-advisory-budget-total',
                QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL,
            )
        )
        tokens.append(
            _budget_rows_token(
                'ruff-ignored-advisory-budget-by-rule',
                QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE,
            )
        )
        tokens.append(
            _budget_rows_token(
                'ruff-ignored-advisory-budget-by-path-root',
                QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT,
            )
        )
    return tuple(tokens)


def _budget_total_token(label: str, value: int | None) -> str:
    return f'{label}:{value}' if value is not None else f'{label}:none'


def _resolve_ruff_advisory_inputs(
    value: RuffAdvisoryCacheInputs | None,
    *,
    default: RuffAdvisoryCacheInputs,
) -> RuffAdvisoryCacheInputs:
    return default if value is None else value


def _budget_rows_token(label: str, rows: Sequence[tuple[str, int]]) -> str:
    normalized = tuple(
        f'{name.strip()}={maximum}' for name, maximum in rows if name.strip() and maximum >= 0
    )
    return '{}:{}'.format(label, ','.join(normalized) if normalized else 'none')


def _tool_tokens(modes: Sequence[str]) -> tuple[str, ...]:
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


def _scope_tokens(root: Path, modes: Sequence[str]) -> tuple[str, ...]:
    tokens = []
    if _has_ruff_mode(modes):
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


def _repo_state_globs(modes: Sequence[str]) -> tuple[str, ...]:
    globs = []
    if _has_ruff_mode(modes):
        globs.extend(_scope_globs(QUALITY_STRICT_RUFF_SCOPE, suffixes=_PYTHON_SUFFIXES))
    if bool({'markdownlint', 'mdformat'} & set(modes)):
        globs.extend(_scope_globs(QUALITY_STRICT_MARKDOWN_SCOPE, suffixes=_MARKDOWN_SUFFIXES))
    if 'vale' in modes:
        globs.extend(_scope_globs(QUALITY_STRICT_VALE_SCOPE, suffixes=_MARKDOWN_SUFFIXES))
    return tuple(globs or ('**',))


def _scope_globs(scope: Sequence[str], *, suffixes: Iterable[str]) -> tuple[str, ...]:
    suffix_set = frozenset(str(suffix).lower() for suffix in suffixes)
    globs = []
    for raw_path in scope:
        token = str(raw_path or '').strip().replace('\\', '/')
        if not token:
            continue
        if any(marker in token for marker in ('*', '?', '[')):
            globs.append(token)
            continue
        normalized = token.rstrip('/')
        if not normalized:
            continue
        suffix = Path(normalized).suffix.lower()
        if suffix:
            if suffix in suffix_set:
                globs.append(normalized)
            continue
        globs.extend(f'{normalized}/**/*{suffix}' for suffix in sorted(suffix_set))
    return tuple(dict.fromkeys(globs))


def _has_ruff_mode(modes: Sequence[str]) -> bool:
    return bool({'ruff', 'ruff-advisory', 'ruff-ignored-advisory'} & set(modes))


def _normalize_rule_tokens(raw_rules: Sequence[str]) -> tuple[str, ...]:
    rules = []
    seen = set()
    for raw_rule in raw_rules:
        for token in str(raw_rule or '').split(','):
            rule = token.strip().upper()
            if rule and rule not in seen:
                rules.append(rule)
                seen.add(rule)
    return tuple(rules)


def _scoped_file_tokens(
    root: Path, scope: Sequence[str], *, suffixes: Iterable[str]
) -> tuple[str, ...]:
    suffix_set = frozenset(suffix.lower() for suffix in suffixes)
    tokens = []
    for raw_path in scope:
        raw = Path(str(raw_path))
        resolved = raw if raw.is_absolute() else root / raw
        tokens.append(f'scope:{raw.as_posix()}')
        for candidate in _iter_scope_files(resolved, suffixes=suffix_set):
            token = _repo_content_token(root, candidate, label='scope-file')
            if token is not None:
                tokens.append(token)
    return tuple(tokens)


def _iter_scope_files(path: Path, *, suffixes: frozenset[str]) -> tuple[Path, ...]:
    if path.is_file():
        return (path,) if path.suffix.lower() in suffixes else ()
    if not path.is_dir():
        return ()
    return tuple(
        candidate
        for candidate in sorted(path.rglob('*'))
        if candidate.is_file() and candidate.suffix.lower() in suffixes
    )


def _repo_content_path_tokens(root: Path, paths: Iterable[str]) -> tuple[str, ...]:
    tokens = []
    for raw_path in paths:
        path = Path(str(raw_path))
        resolved = path if path.is_absolute() else root / path
        token = _repo_content_token(root, resolved, label=path.as_posix())
        if token is not None:
            tokens.append(token)
    return tuple(tokens)


def _repo_content_token(root: Path, path: Path, *, label: str) -> str | None:
    digest = file_content_digest(path)
    if digest is None:
        return None
    try:
        path_label = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        path_label = path.resolve().as_posix()
    return f'{label}:{path_label}:{digest}'


def _resolve_cache_override(root: Path, raw_path: str) -> Path:
    path = Path(raw_path).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (root / path).resolve()


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_RUFF_ADVISORY_CACHE_INPUTS = RuffAdvisoryCacheInputs(
    rules=QUALITY_STRICT_RUFF_ADVISORY_RULES,
    output_file=str(QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE),
    summary_output_file=str(QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE),
)
_DEFAULT_RUFF_IGNORED_ADVISORY_CACHE_INPUTS = RuffAdvisoryCacheInputs(
    rules=QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES,
    output_file=str(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE),
    summary_output_file=str(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE),
)
