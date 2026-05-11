"""Semantic identifier review cache fingerprint inputs.

Responsibility: compute cache fingerprints for full-scope semantic identifier review.
Usage: import from the semantic identifier CLI and policy runtime preflight.
Boundary: fingerprint input resolution only; identifier review validation stays in the CLI check.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.loading as review_policy
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.structured_keys as structured_key_runtime
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.paths import existing_files
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.policy import (
    SemanticIdentifierReviewPolicy,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_content_fingerprint as fingerprint_path_content_fingerprint,
)

# ============================================================================
# Types and Constants
# ============================================================================

POLICY_REL_PATH = review_policy.POLICY_PATH
CACHE_ENV = 'DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'semantic_identifier_review.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/semantic_identifier_review.json')

# ============================================================================
# Public API
# ============================================================================


def compute_semantic_identifier_review_fingerprint(
    root: Path,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
    paths: Sequence[str] = (),
    policy_view: Optional[SemanticIdentifierReviewPolicy] = None,
) -> Optional[str]:
    """Compute the full-scope semantic identifier review cache fingerprint."""
    if changed_only or base or head or paths:
        return None
    view = policy_view or review_policy.load_semantic_identifier_review_policy()
    targets = _iter_default_targets(root, view)
    fingerprint_paths = _semantic_identifier_review_fingerprint_paths(root, targets)
    scope_fingerprint = fingerprint_path_content_fingerprint(fingerprint_paths)
    if not scope_fingerprint:
        return None
    return digest_tokens(('semantic_identifier_review', str(CACHE_VERSION), scope_fingerprint))


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_default_targets(
    root: Path,
    policy_view: SemanticIdentifierReviewPolicy,
) -> Tuple[str, ...]:
    collected: List[str] = []
    for rel_root in policy_view.all_scan_python_roots:
        scan_root = root / rel_root
        if not scan_root.exists():
            continue
        for path in scan_root.rglob('*.py'):
            rel = path.relative_to(root).as_posix()
            if _should_skip_path(rel, policy_view):
                continue
            collected.append(rel)
    return tuple(sorted(set(collected)))


def _should_skip_path(path: str, policy_view: SemanticIdentifierReviewPolicy) -> bool:
    normalized = _normalize_path(path)
    if any(
        normalized == prefix or normalized.startswith(f'{prefix}/')
        for prefix in policy_view.skip_prefixes
    ):
        return True
    return any(part in policy_view.skip_segments for part in normalized.split('/'))


def _normalize_path(path: str) -> str:
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _semantic_identifier_review_fingerprint_paths(
    root: Path,
    targets: Iterable[str],
) -> Tuple[Path, ...]:
    policy_file = getattr(review_policy, '__file__', None)
    structured_key_file = getattr(structured_key_runtime, '__file__', None)
    return existing_files(
        (
            *(root / rel for rel in targets),
            root / POLICY_REL_PATH,
            *((Path(str(policy_file)),) if policy_file else ()),
            *((Path(str(structured_key_file)),) if structured_key_file else ()),
            Path(__file__),
        )
    )
