"""Integration runtime context helpers.

Responsibility: resolve canonical integration env, compose file, profiles, and project identity.
Usage: import from package-owned integration runtimes.
Boundary: environment and path resolution only; no CLI bootstrap or evidence lifecycle.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.repo.env.assembly import ensure_duckdb_path
from di_effect_tooling.repo.env.assembly import load_runtime_env
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env.resolution import resolve_env_file_layers
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.tool_stack.compose.execution import parse_csv_tokens

# ============================================================================
# Types and Constants
# ============================================================================

COMPOSE_PARALLEL_LIMIT_AUTO = 'auto'
_COMPOSE_PARALLEL_LIMIT_FALLBACK = 4

# ============================================================================
# Public API
# ============================================================================


@frozen
class IntegrationRuntimeContext:
    """Resolved integration runtime execution context."""

    root: Path
    env: Dict[str, str]
    resolved_env_file: Optional[Path]
    compose_file: Path
    profiles: Tuple[str, ...]
    project_name: str


def build_integration_runtime_context(
    args: object,
    *,
    root: Optional[Path] = None,
    base_env: Optional[Mapping[str, str]] = None,
    set_python_no_bytecode: bool,
) -> IntegrationRuntimeContext:
    """Resolve one canonical integration runtime context."""
    base_root = root or repo_root()
    env = dict(base_env or os.environ)
    if set_python_no_bytecode:
        env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    parallel_limit = resolve_integration_parallel_limit(getattr(args, 'parallel_limit', None))
    if parallel_limit:
        env['COMPOSE_PARALLEL_LIMIT'] = parallel_limit
    env, resolved_env_file = load_runtime_env(
        root=base_root,
        base_env=env,
        env_file=getattr(args, 'env_file', None),
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )
    if resolved_env_file:
        ensure_duckdb_path(env, base_root)
    compose_file = resolve_repo_path(base_root, str(getattr(args, 'compose_file', '')))
    profiles = tuple(parse_csv_tokens(getattr(args, 'profile', '')))
    return IntegrationRuntimeContext(
        root=base_root,
        env=env,
        resolved_env_file=resolved_env_file,
        compose_file=compose_file,
        profiles=profiles,
        project_name=compose_file.parent.name,
    )


def resolve_integration_parallel_limit(value: object) -> str:
    """Resolve compose parallelism from explicit value or machine-sized auto mode."""
    raw = str(value or '').strip()
    if not raw:
        return ''
    if raw.lower() != COMPOSE_PARALLEL_LIMIT_AUTO:
        return raw
    return str(max(1, available_cpu_count(fallback=_COMPOSE_PARALLEL_LIMIT_FALLBACK)))


def record_missing_env_file_assumption(evidence: EvidenceSession) -> None:
    """Record the canonical missing-env-file assumption."""
    record_assumption(
        evidence.evidence_dir,
        context='integration env file not found',
        decision='use environment variables only',
        alternatives=['explicit --env-file'],
        reason='continue integration workflow without blocking on env file discovery',
        revisit=True,
    )


def record_missing_profiles_assumption(evidence: EvidenceSession) -> None:
    """Record the canonical missing-profile assumption."""
    record_assumption(
        evidence.evidence_dir,
        context='compose profiles not provided',
        decision='run without profile overrides',
        alternatives=['--profile heavy'],
        reason='use compose defaults without blocking on profile selection',
    )
