"""Governance surface policy preflight probes.

Responsibility: short-circuit cached governance surface checks before process spawning.
Usage: imported by the policy runtime step registry for focused governance checks.
Boundary: cache probes only; governance issue collection stays in surface modules.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.surfaces.governance.language.ai_signature_residue as ai_signature_residue
import di_effect_tooling.repo.policy.checks.surfaces.governance.policy.boundaries.public_private_alias as public_private_alias

from .cache_hits.bindings import EntrypointCacheHitCheck
from .cache_hits.model import PythonEntryPointProbeSpec

# ============================================================================
# Types and Constants
# ============================================================================

_AI_SIGNATURE_RESIDUE_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.governance.language.ai_signature_residue'
)
_PUBLIC_PRIVATE_ALIAS_MODULE = (
    'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias'
)
_AI_SIGNATURE_RESIDUE_PROBE = PythonEntryPointProbeSpec.from_authority(
    ai_signature_residue,
    module=_AI_SIGNATURE_RESIDUE_MODULE,
)
_PUBLIC_PRIVATE_ALIAS_PROBE = PythonEntryPointProbeSpec.from_authority(
    public_private_alias,
    module=_PUBLIC_PRIVATE_ALIAS_MODULE,
)

# ============================================================================
# Module State
# ============================================================================

AI_SIGNATURE_RESIDUE_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _AI_SIGNATURE_RESIDUE_PROBE,
    ai_signature_residue.CACHE_KEY,
    ai_signature_residue,
    'compute_ai_signature_residue_fingerprint',
)
PUBLIC_PRIVATE_ALIAS_PREFLIGHT_CACHE_HIT = EntrypointCacheHitCheck(
    _PUBLIC_PRIVATE_ALIAS_PROBE,
    public_private_alias.CACHE_KEY,
    public_private_alias,
    'compute_public_private_alias_fingerprint',
)
