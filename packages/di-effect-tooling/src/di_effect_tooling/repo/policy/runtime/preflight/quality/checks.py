"""Quality-oriented policy preflight probes.

Responsibility: Short-circuit cached quality checks before process spawning.
Usage: Imported by the policy preflight dispatcher for quality step identities.
Boundary: Cache probing only; quality command execution stays in quality CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from dataclasses import dataclass
from pathlib import Path

import di_effect_tooling.docs.quality.strict.cache as strict_audit_cache
import di_effect_tooling.lint.cli.deptry as deptry_check
import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.runtime.cache import load_cache_entries
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_MDFORMAT_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_CONFIG
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES
from di_effect_tooling.lint.gate_policy import (
    QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE,
)
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_VALE_CONFIG
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import CommandCacheContext
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import cache_entry_matches
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import repo_state_entry_matches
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


@dataclass(frozen=True)
class StrictAuditCacheInputs:
    """Resolved strict-audit runtime options that affect cache reuse."""

    ruff_config: str
    ruff_output_file: str
    ruff_advisory_rules: str
    ruff_advisory_output_file: str
    ruff_advisory_summary_output_file: str
    ruff_ignored_advisory_rules: str
    ruff_ignored_advisory_output_file: str
    ruff_ignored_advisory_summary_output_file: str
    markdownlint_config: str
    mdformat_config: str
    vale_config: str


def strict_audits_preflight_cache_hit(root: Path, step: dict, step_env: dict[str, str]) -> bool:
    """Return whether strict quality audits can be skipped because cache is fresh."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _CACHE_BINDING)
    if '--refresh-baselines' in command or not cache_context.enabled():
        return False
    modes = cache_context.option_values('--mode') or list(QUALITY_STRICT_AUDIT_MODES)
    cache_path = strict_audit_cache.resolve_strict_audit_cache_path(
        root,
        cache_context.option_value('--cache-path'),
        env=step_env,
    )
    cache_entries = strict_audit_cache.load_strict_audit_cache(cache_path)
    ruff_config = cache_context.option_value('--ruff-config') or str(QUALITY_STRICT_RUFF_CONFIG)
    markdownlint_config = cache_context.option_value('--markdownlint-config') or str(
        QUALITY_STRICT_MARKDOWNLINT_CONFIG
    )
    mdformat_config = cache_context.option_value('--mdformat-config') or str(
        QUALITY_STRICT_MDFORMAT_CONFIG
    )
    vale_config = cache_context.option_value('--vale-config') or str(QUALITY_STRICT_VALE_CONFIG)
    ruff_output_file = cache_context.option_value('--ruff-output-file') or (
        'var/reports/quality/strict-ruff.json'
    )
    ruff_advisory_rules = cache_context.option_value('--ruff-advisory-rules') or ','.join(
        QUALITY_STRICT_RUFF_ADVISORY_RULES
    )
    ruff_advisory_output_file = cache_context.option_value('--ruff-advisory-output-file') or str(
        QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE
    )
    ruff_advisory_summary_output_file = cache_context.option_value(
        '--ruff-advisory-summary-output-file'
    ) or str(QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE)
    ruff_ignored_advisory_rules = cache_context.option_value(
        '--ruff-ignored-advisory-rules'
    ) or ','.join(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES)
    ruff_ignored_advisory_output_file = cache_context.option_value(
        '--ruff-ignored-advisory-output-file'
    ) or str(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE)
    ruff_ignored_advisory_summary_output_file = cache_context.option_value(
        '--ruff-ignored-advisory-summary-output-file'
    ) or str(QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE)
    inputs = StrictAuditCacheInputs(
        ruff_config=ruff_config,
        ruff_output_file=ruff_output_file,
        ruff_advisory_rules=ruff_advisory_rules,
        ruff_advisory_output_file=ruff_advisory_output_file,
        ruff_advisory_summary_output_file=ruff_advisory_summary_output_file,
        ruff_ignored_advisory_rules=ruff_ignored_advisory_rules,
        ruff_ignored_advisory_output_file=ruff_ignored_advisory_output_file,
        ruff_ignored_advisory_summary_output_file=ruff_ignored_advisory_summary_output_file,
        markdownlint_config=markdownlint_config,
        mdformat_config=mdformat_config,
        vale_config=vale_config,
    )
    if _strict_audit_cache_hit(
        cache_entries,
        root=root,
        modes=modes,
        inputs=inputs,
    ):
        return True
    return all(
        _strict_audit_cache_hit(
            cache_entries,
            root=root,
            modes=[mode],
            inputs=inputs,
        )
        for mode in modes
    )


def json_rendering_preflight_cache_hit(root: Path, step: dict, step_env: dict[str, str]) -> bool:
    """Return whether JSON-rendering validation can be skipped from cache."""
    command = step_command(step)
    cache_context = CommandCacheContext(command, step_env, _JSON_RENDERING_CACHE_BINDING)
    if not cache_context.enabled():
        return False
    explicit_paths = _json_rendering_positional_paths(command) or None
    changed_only = '--changed-only' in command
    if (
        not explicit_paths
        and not changed_only
        and _json_rendering_repo_state_cache_hit(
            root,
            step_env=step_env,
            cache_context=cache_context,
        )
    ):
        return True
    fingerprint = json_rendering.compute_json_rendering_fingerprint(
        root,
        explicit_paths=explicit_paths,
        changed_only=changed_only,
        base=cache_context.option_value('--base'),
        head=cache_context.option_value('--head'),
    )
    return cache_context.entry_matches(
        root,
        load_entries=load_cache_entries,
        key=json_rendering.CACHE_KEY,
        fingerprint=fingerprint,
    )


def deptry_preflight_cache_hit(root: Path, step: dict, step_env: dict[str, str]) -> bool:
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


# ============================================================================
# Private Helpers
# ============================================================================


def _strict_audit_cache_hit(
    cache_entries: dict[str, object],
    *,
    root: Path,
    modes: list[str],
    inputs: StrictAuditCacheInputs,
) -> bool:
    if not _strict_audit_artifacts_exist(
        root,
        modes=modes,
        ruff_output_file=inputs.ruff_output_file,
        ruff_advisory_output_file=inputs.ruff_advisory_output_file,
        ruff_advisory_summary_output_file=inputs.ruff_advisory_summary_output_file,
        ruff_ignored_advisory_output_file=inputs.ruff_ignored_advisory_output_file,
        ruff_ignored_advisory_summary_output_file=(
            inputs.ruff_ignored_advisory_summary_output_file
        ),
    ):
        return False
    key = strict_audit_cache.cache_key(modes)
    repo_state = strict_audit_cache.compute_repo_state(
        root,
        modes=modes,
        ruff_config=inputs.ruff_config,
        ruff_output_file=inputs.ruff_output_file,
        ruff_advisory=_ruff_advisory_cache_inputs(inputs),
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(inputs),
        markdownlint_config=inputs.markdownlint_config,
        mdformat_config=inputs.mdformat_config,
        vale_config=inputs.vale_config,
    )
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=key,
        scope=strict_audit_cache.repo_state_scope(modes),
        current_state=repo_state,
    ):
        return True
    fingerprint = strict_audit_cache.compute_fingerprint(
        root,
        modes=modes,
        ruff_config=inputs.ruff_config,
        ruff_output_file=inputs.ruff_output_file,
        ruff_advisory=_ruff_advisory_cache_inputs(inputs),
        ruff_ignored_advisory=_ruff_ignored_advisory_cache_inputs(inputs),
        markdownlint_config=inputs.markdownlint_config,
        mdformat_config=inputs.mdformat_config,
        vale_config=inputs.vale_config,
    )
    return bool(fingerprint) and cache_entry_matches(
        cache_entries,
        key=key,
        fingerprint=fingerprint,
    )


def _ruff_advisory_cache_inputs(
    inputs: StrictAuditCacheInputs,
) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=_rule_tokens(inputs.ruff_advisory_rules),
        output_file=inputs.ruff_advisory_output_file,
        summary_output_file=inputs.ruff_advisory_summary_output_file,
    )


def _ruff_ignored_advisory_cache_inputs(
    inputs: StrictAuditCacheInputs,
) -> strict_audit_cache.RuffAdvisoryCacheInputs:
    return strict_audit_cache.RuffAdvisoryCacheInputs(
        rules=_rule_tokens(inputs.ruff_ignored_advisory_rules),
        output_file=inputs.ruff_ignored_advisory_output_file,
        summary_output_file=inputs.ruff_ignored_advisory_summary_output_file,
    )


def _strict_audit_artifacts_exist(
    root: Path,
    *,
    modes: list[str],
    ruff_output_file: str,
    ruff_advisory_output_file: str,
    ruff_advisory_summary_output_file: str,
    ruff_ignored_advisory_output_file: str,
    ruff_ignored_advisory_summary_output_file: str,
) -> bool:
    required = []
    if 'ruff' in modes and ruff_output_file:
        required.append(ruff_output_file)
    if 'ruff-advisory' in modes and ruff_advisory_output_file:
        required.append(ruff_advisory_output_file)
    if 'ruff-advisory' in modes and ruff_advisory_summary_output_file:
        required.append(ruff_advisory_summary_output_file)
    if 'ruff-ignored-advisory' in modes and ruff_ignored_advisory_output_file:
        required.append(ruff_ignored_advisory_output_file)
    if 'ruff-ignored-advisory' in modes and ruff_ignored_advisory_summary_output_file:
        required.append(ruff_ignored_advisory_summary_output_file)
    return all(_artifact_exists(root, path) for path in required)


def _artifact_exists(root: Path, raw_path: str) -> bool:
    path = Path(raw_path)
    resolved = path if path.is_absolute() else root / path
    return resolved.is_file()


def _rule_tokens(raw_rules: str) -> tuple[str, ...]:
    rules = []
    seen = set()
    for token in str(raw_rules or '').split(','):
        rule = token.strip().upper()
        if rule and rule not in seen:
            rules.append(rule)
            seen.add(rule)
    return tuple(rules)


def _json_rendering_repo_state_cache_hit(
    root: Path,
    *,
    step_env: dict[str, str],
    cache_context: CommandCacheContext,
) -> bool:
    cache_entries = cache_context.entries(root, load_entries=load_cache_entries)
    repo_state = json_rendering.compute_json_rendering_repo_state(root, env=step_env)
    return repo_state_entry_matches(
        root,
        cache_entries,
        key=json_rendering.CACHE_KEY,
        scope=json_rendering.json_rendering_repo_state_scope(root),
        current_state=repo_state,
    )


def _json_rendering_positional_paths(command: list[str]) -> list[str]:
    values: list[str] = []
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
