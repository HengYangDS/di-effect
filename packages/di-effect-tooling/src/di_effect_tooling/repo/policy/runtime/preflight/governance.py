"""Governance-oriented policy preflight probes.

Responsibility: Short-circuit cached governance and docs checks before process spawning.
Usage: Imported by the policy preflight dispatcher for governance step labels.
Boundary: Probe governance caches only; evidence emission stays outside this module.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

import di_effect_tooling.docs.docos.registry.cache as registry_sync_cache
import di_effect_tooling.docs.docos.registry.sync as registry_sync
import di_effect_tooling.repo.compliance.reporting.sources as compliance_report
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.cache as artifact_paths_cache
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.cache as identifier_review_cache
import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as command_literals
import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as convergence_shape
import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.fingerprint as agent_directives_cache
import di_effect_tooling.repo.policy.checks.surfaces.text_boundary as text_boundary
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries

from .cache_hits.bindings import EntrypointCacheHitCheck
from .cache_hits.core import CommandCacheContext
from .cache_hits.core import bound_cache_entry_matches
from .cache_hits.core import cache_entry_matches
from .cache_hits.core import repo_state_entry_matches
from .cache_hits.core import step_command
from .cache_hits.entrypoints import resolve_probe_payload
from .cache_hits.model import PreflightCacheBindingSpec
from .cache_hits.model import PythonEntryPointProbeSpec

# ============================================================================
# Types and Constants
# ============================================================================

_OPENSPEC_ARTIFACT_PATHS_MODULE = 'di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths'
_DOC_REGISTRY_SYNC_MODULE = 'di_effect_tooling.docs.docos.registry.cli.sync'
_COMPLIANCE_REPORT_MODULE = 'di_effect_tooling.repo.compliance.reporting.control'
_COMMAND_LITERALS_MODULE = 'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals'
_CONVERGENCE_SHAPE_MODULE = 'di_effect_tooling.repo.policy.checks.cli.governance.convergence.shape'
_AGENT_DIRECTIVES_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.directives'
)
_SEMANTIC_IDENTIFIER_REVIEW_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.governance.language.identifier_review'
)
_OPENSPEC_ARTIFACT_PATHS_PROBE = PythonEntryPointProbeSpec.from_authority(
    artifact_paths_cache,
    module=_OPENSPEC_ARTIFACT_PATHS_MODULE,
)
_DOC_REGISTRY_SYNC_PROBE = PythonEntryPointProbeSpec.from_authority(
    registry_sync_cache,
    module=_DOC_REGISTRY_SYNC_MODULE,
    required_payload_tokens=('--check',),
    cache_env_attr='DOC_REGISTRY_SYNC_CACHE_ENV',
    cache_path_env_attr='DOC_REGISTRY_SYNC_CACHE_PATH_ENV',
    default_cache_path_attr='DOC_REGISTRY_SYNC_DEFAULT_CACHE_PATH',
    cache_version_attr=None,
)
_COMPLIANCE_REPORT_PROBE = PythonEntryPointProbeSpec.from_authority(
    compliance_report,
    module=_COMPLIANCE_REPORT_MODULE,
)
_COMMAND_LITERALS_PROBE = PythonEntryPointProbeSpec.from_authority(
    command_literals,
    module=_COMMAND_LITERALS_MODULE,
)
_CONVERGENCE_SHAPE_PROBE = PythonEntryPointProbeSpec.from_authority(
    convergence_shape,
    module=_CONVERGENCE_SHAPE_MODULE,
)
_AGENT_DIRECTIVES_PROBE = PythonEntryPointProbeSpec.from_authority(
    agent_directives_cache,
    module=_AGENT_DIRECTIVES_MODULE,
)
_SEMANTIC_IDENTIFIER_REVIEW_PROBE = PythonEntryPointProbeSpec.from_authority(
    identifier_review_cache,
    module=_SEMANTIC_IDENTIFIER_REVIEW_MODULE,
)
_TEXT_BOUNDARY_CACHE_BINDING = PreflightCacheBindingSpec.from_authority(text_boundary)

# ============================================================================
# Public API
# ============================================================================


def doc_registry_sync_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether doc-registry sync cache can skip this step before spawning a process."""
    payload = resolve_probe_payload(step, step_env, spec=_DOC_REGISTRY_SYNC_PROBE)
    if payload is None:
        return False
    targets = [Path(item) for item in payload if item != '--check']
    (
        ssot_root,
        taxonomy_path,
        registry_path,
        registry_md_path,
        redirects_path,
    ) = registry_sync.resolve_registry_sync_paths(
        root,
        redirects=registry_sync.DEFAULT_REDIRECTS,
    )
    current_paths, scope_rel_paths, current_rel_paths = registry_sync.resolve_scope_state(
        root,
        ssot_root,
        targets or None,
    )
    fingerprint = registry_sync_cache.compute_fingerprint(
        root,
        current_paths=current_paths,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
        taxonomy_path=taxonomy_path,
        redirects_path=redirects_path,
        registry_md_input_path=None,
        source='filesystem',
        prune=True,
    )
    output_fingerprints = registry_sync_cache.compute_output_fingerprints(
        [registry_path, registry_md_path]
    )
    if output_fingerprints is None:
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_DOC_REGISTRY_SYNC_PROBE.binding,
        load_entries=registry_sync_cache.load_entries,
        key=registry_sync_cache.cache_key(
            registry_path=registry_path,
            registry_md_path=registry_md_path,
            source='filesystem',
            prune=True,
            scope_rel_paths=scope_rel_paths,
        ),
        fingerprint=fingerprint,
        outputs=output_fingerprints,
    )


def compliance_report_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether compliance-report generation can be skipped from cache."""
    payload = resolve_probe_payload(step, step_env, spec=_COMPLIANCE_REPORT_PROBE)
    if payload is None:
        return False
    output_path = _compliance_report_output_path(payload)
    if output_path is None:
        return False
    output_fingerprint = compliance_report.compute_compliance_report_output_fingerprint(
        root,
        output_path,
    )
    if output_fingerprint is None:
        return False
    cache_context = CommandCacheContext(
        step_command(step),
        step_env,
        _COMPLIANCE_REPORT_PROBE.binding,
    )
    if not cache_context.enabled():
        return False
    cache_entries = cache_context.entries(root, load_entries=load_cache_entries)
    if _compliance_report_repo_state_cache_hit(
        root,
        step_env=step_env,
        cache_entries=cache_entries,
        output_fingerprint=output_fingerprint,
    ):
        return True
    fingerprint = compliance_report.compute_compliance_report_fingerprint(root)
    if not fingerprint:
        return False
    return cache_entry_matches(
        cache_entries,
        compliance_report.CACHE_KEY,
        fingerprint,
        outputs=output_fingerprint,
    )


def text_boundary_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether text-boundary usage can be skipped because cache is fresh."""
    cache_context = CommandCacheContext(
        step_command(step),
        step_env,
        _TEXT_BOUNDARY_CACHE_BINDING,
    )
    if not cache_context.enabled():
        return False
    cache_entries = cache_context.entries(root, load_entries=load_cache_entries)
    repo_state = text_boundary.compute_text_boundary_repo_state(root, env=step_env)
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=text_boundary.CACHE_KEY,
        scope=text_boundary.text_boundary_repo_state_scope(root),
        current_state=repo_state,
    ):
        return True
    return cache_entry_matches(
        cache_entries,
        text_boundary.CACHE_KEY,
        text_boundary.compute_text_boundary_fingerprint(root),
    )


def command_literals_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether command-literal validation can be skipped because cache is fresh."""
    payload = resolve_probe_payload(step, step_env, spec=_COMMAND_LITERALS_PROBE)
    if payload is None or payload:
        return False
    cache_context = CommandCacheContext(
        step_command(step),
        step_env,
        _COMMAND_LITERALS_PROBE.binding,
    )
    if not cache_context.enabled():
        return False
    cache_entries = cache_context.entries(root, load_entries=load_cache_entries)
    repo_state = command_literals.compute_command_literal_repo_state(root, env=step_env)
    if repo_state_entry_matches(
        root,
        cache_entries,
        key=command_literals.CACHE_KEY,
        scope=command_literals.command_literal_repo_state_scope(root),
        current_state=repo_state,
    ):
        return True
    fingerprint = command_literals.compute_command_literal_fingerprint(root)
    if not fingerprint:
        return False
    return cache_entry_matches(cache_entries, command_literals.CACHE_KEY, fingerprint)


def convergence_shape_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether convergence-shape cache can skip this step before spawn."""
    payload = resolve_probe_payload(step, step_env, spec=_CONVERGENCE_SHAPE_PROBE)
    if payload is None:
        return False
    parsed = convergence_shape.parse_convergence_shape_args(payload)
    if isinstance(parsed, str):
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_CONVERGENCE_SHAPE_PROBE.binding,
        load_entries=load_cache_entries,
        key=convergence_shape.CACHE_KEY,
        fingerprint=convergence_shape.compute_convergence_shape_fingerprint(
            root,
            scan_roots=parsed.scan_roots,
            budget=parsed.budget,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _compliance_report_output_path(payload: object) -> Optional[Path]:
    if not isinstance(payload, (list, tuple)):
        return None
    output_path = None
    index = 0
    tokens = [str(item) for item in payload]
    while index < len(tokens):
        arg_value = str(tokens[index])
        if arg_value == '--output':
            if index + 1 >= len(tokens):
                return None
            output_path = Path(str(tokens[index + 1]))
            index += 2
            continue
        if arg_value.startswith('--output='):
            output_path = Path(arg_value.split('=', 1)[1])
            index += 1
            continue
        return None
    return output_path or compliance_report.DEFAULT_OUTPUT_REL


def _compliance_report_repo_state_cache_hit(
    root: Path,
    *,
    step_env: Dict[str, str],
    cache_entries: Dict[str, object],
    output_fingerprint: Dict[str, str],
) -> bool:
    repo_state = compliance_report.compute_compliance_report_repo_state(root, env=step_env)
    return repo_state_entry_matches(
        root,
        cache_entries,
        key=compliance_report.CACHE_KEY,
        scope=compliance_report.compliance_report_repo_state_scope(root),
        current_state=repo_state,
        outputs=output_fingerprint,
    )


# ============================================================================
# Module State
# ============================================================================

OPENSPEC_ARTIFACT_PATHS_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _OPENSPEC_ARTIFACT_PATHS_PROBE,
    artifact_paths_cache.CACHE_KEY,
    artifact_paths_cache,
    'compute_fingerprint',
    allow_payload=True,
)
COMMAND_LITERALS_PREFLIGHT_CACHE_HIT = command_literals_preflight_cache_hit
SEMANTIC_IDENTIFIER_REVIEW_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _SEMANTIC_IDENTIFIER_REVIEW_PROBE,
    identifier_review_cache.CACHE_KEY,
    identifier_review_cache,
    'compute_semantic_identifier_review_fingerprint',
)
AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _AGENT_DIRECTIVES_PROBE,
    agent_directives_cache.CACHE_KEY,
    agent_directives_cache,
    'compute_agent_directives_fingerprint',
)
