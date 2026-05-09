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
from typing import Sequence

import di_effect_tooling.docs.docos.registry.cache as registry_sync_cache
import di_effect_tooling.docs.docos.registry.sync as registry_sync
import di_effect_tooling.repo.compliance.reporting.sources as compliance_report
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.cache as artifact_paths_cache
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.cache as identifier_review_cache
import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as command_literals
import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as convergence_shape
import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy as agent_directives
import di_effect_tooling.repo.policy.checks.surfaces.text_boundary as text_boundary
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.runtime.shape import mapping_or_empty

from .cache_hits.core import CommandCacheContext
from .cache_hits.core import bound_cache_entry_matches
from .cache_hits.core import cache_entry_matches
from .cache_hits.core import step_command
from .cache_hits.entrypoints import entrypoint_cache_hit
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
    agent_directives,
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


def openspec_artifact_paths_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether OpenSpec artifact-path cache can skip this step before spawn."""
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=_OPENSPEC_ARTIFACT_PATHS_PROBE,
        load_entries=load_cache_entries,
        key=artifact_paths_cache.CACHE_KEY,
        fingerprint=artifact_paths_cache.compute_fingerprint,
        allow_payload=True,
    )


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
    output_path = _compliance_report_output_from_payload(payload)
    if output_path is None:
        return False
    output_fingerprint = compliance_report.compute_compliance_report_output_fingerprint(
        root,
        output_path,
    )
    if output_fingerprint is None:
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_COMPLIANCE_REPORT_PROBE.binding,
        load_entries=load_cache_entries,
        key=compliance_report.CACHE_KEY,
        fingerprint=compliance_report.compute_compliance_report_fingerprint(root),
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
    cached = mapping_or_empty(cache_entries.get(text_boundary.CACHE_KEY))
    repo_state = text_boundary.compute_text_boundary_repo_state(root, env=step_env)
    if repo_state is not None and cached.get('repo_state') == repo_state:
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
    """Return whether command-literal cache can skip this step before spawn."""
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=_COMMAND_LITERALS_PROBE,
        load_entries=load_cache_entries,
        key=command_literals.CACHE_KEY,
        fingerprint=command_literals.compute_command_literal_fingerprint,
    )


def semantic_identifier_review_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether semantic-identifier review cache can skip this step before spawn."""
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=_SEMANTIC_IDENTIFIER_REVIEW_PROBE,
        load_entries=load_cache_entries,
        key=identifier_review_cache.CACHE_KEY,
        fingerprint=identifier_review_cache.compute_semantic_identifier_review_fingerprint,
    )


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


def agent_directives_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether agent-directives cache can skip this step before spawn."""
    return entrypoint_cache_hit(
        root,
        step,
        step_env,
        spec=_AGENT_DIRECTIVES_PROBE,
        load_entries=load_cache_entries,
        key=agent_directives.CACHE_KEY,
        fingerprint=agent_directives.compute_agent_directives_fingerprint,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _compliance_report_output_from_payload(payload: Sequence[str]) -> Optional[Path]:
    output = None
    index = 0
    tokens = list(payload)
    while index < len(tokens):
        arg_value = str(tokens[index])
        if arg_value == '--output':
            if index + 1 >= len(tokens):
                return None
            output = Path(str(tokens[index + 1]))
            index += 2
            continue
        if arg_value.startswith('--output='):
            output = Path(arg_value.split('=', 1)[1])
            index += 1
            continue
        return None
    return output or compliance_report.DEFAULT_OUTPUT_REL
