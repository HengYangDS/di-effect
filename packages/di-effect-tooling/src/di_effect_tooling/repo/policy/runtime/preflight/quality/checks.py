"""Quality-oriented policy preflight probes.

Responsibility: Short-circuit cached quality checks before process spawning.
Usage: Imported by the policy preflight dispatcher for quality step identities.
Boundary: Cache probing only; quality command execution stays in quality CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Dict
from typing import List

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.lint.cli.deptry as deptry_check
import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import CommandCacheContext
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import step_command
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PreflightCacheBindingSpec,
)

# ============================================================================
# Types and Constants
# ============================================================================

_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(strict_audit_cache)
_JSON_RENDERING_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(json_rendering)
_DEPTRY_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(deptry_check)

# ============================================================================
# Public API
# ============================================================================


def strict_audits_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether strict quality audits can be skipped because cache is fresh."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _CACHE_BINDING)
    if '--refresh-baselines' in command or not cache_context.enabled():
        return False
    modes = cache_context.option_values('--mode') or list(QUALITY_STRICT_AUDIT_MODES)
    cache_entries = strict_audit_cache.load_strict_audit_cache(cache_context.path(root))
    ruff_config = cache_context.option_value('--ruff-config') or str(QUALITY_STRICT_RUFF_CONFIG)
    markdownlint_config = cache_context.option_value('--markdownlint-config') or str(
        QUALITY_STRICT_MARKDOWNLINT_CONFIG
    )
    mdformat_config = cache_context.option_value('--mdformat-config') or str(
        QUALITY_STRICT_MDFORMAT_CONFIG
    )
    vale_config = cache_context.option_value('--vale-config') or str(QUALITY_STRICT_VALE_CONFIG)
    fingerprint = strict_audit_cache.compute_fingerprint(
        root,
        modes=modes,
        ruff_config=ruff_config,
        markdownlint_config=markdownlint_config,
        mdformat_config=mdformat_config,
        vale_config=vale_config,
    )
    if strict_audit_cache.cache_hit(
        cache_entries,
        key=strict_audit_cache.cache_key(modes),
        fingerprint=fingerprint,
    ):
        return True
    return all(
        strict_audit_cache.cache_hit(
            cache_entries,
            key=strict_audit_cache.cache_key([mode]),
            fingerprint=strict_audit_cache.compute_fingerprint(
                root,
                modes=[mode],
                ruff_config=ruff_config,
                markdownlint_config=markdownlint_config,
                mdformat_config=mdformat_config,
                vale_config=vale_config,
            ),
        )
        for mode in modes
    )


def json_rendering_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether JSON-rendering validation can be skipped from cache."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _JSON_RENDERING_CACHE_BINDING)
    if not cache_context.enabled():
        return False
    fingerprint = json_rendering.compute_json_rendering_fingerprint(
        root,
        explicit_paths=_json_rendering_positional_paths(command) or None,
        changed_only='--changed-only' in command,
        base=cache_context.option_value('--base'),
        head=cache_context.option_value('--head'),
    )
    return cache_context.entry_matches(
        root,
        load_entries=load_cache_entries,
        key=json_rendering.CACHE_KEY,
        fingerprint=fingerprint,
    )


def deptry_preflight_cache_hit(root: Path, step: dict, step_env: Dict[str, str]) -> bool:
    """Return whether deptry dependency hygiene can be skipped from cache."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _DEPTRY_CACHE_BINDING)
    if not cache_context.enabled():
        return False
    if '--changed-only' in command:
        return False
    packages = deptry_check._governed_package_records(root)
    executable = shutil.which('deptry')
    if packages is None or executable is None:
        return False
    fingerprint = deptry_check.compute_deptry_fingerprint(
        root,
        packages=packages,
        executable=executable,
    )
    return cache_context.entry_matches(
        root,
        load_entries=load_cache_entries,
        key=deptry_check.CACHE_KEY,
        fingerprint=fingerprint,
    )


def _json_rendering_positional_paths(command: List[str]) -> List[str]:
    values: List[str] = []
    skip_next = False
    options_with_values = {'--base', '--head', '--config-path', '--config-section'}
    command_tokens = {
        'di-effect',
        'python',
        '-m',
        'repo',
        'check',
        'quality',
        'json-rendering',
        'run',
    }
    for part in command:
        if skip_next:
            skip_next = False
            continue
        if part in command_tokens or part == '--changed-only':
            continue
        if part.startswith('di_effect_tooling.'):
            continue
        if part.startswith('--'):
            if part in options_with_values:
                skip_next = True
            continue
        values.append(part)
    return values
