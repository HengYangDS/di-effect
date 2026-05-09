"""Shared owner-mapping runtime.

Responsibility: load tracked owner mappings and resolve repo-relative owners.
Usage: import from audits, reports, or other repo-runtime flows that need canonical owner
resolution.
Boundary: parse tracked owner-registry/CODEOWNERS files and perform in-memory pattern matching
only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.runtime.paths.globs import matches_path_glob
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CODEOWNERS_CANDIDATES = (
    'CODEOWNERS',
    '.github/CODEOWNERS',
    'docs/CODEOWNERS',
)
OWNER_MAPPING_POLICY_PATH = Path('.config/tooling/repo/owners.toml')
_MIN_CODEOWNERS_COLUMNS = 2

# ============================================================================
# Public API
# ============================================================================


def resolve_codeowners_path(
    root: Path,
    *,
    candidates: Sequence[str] = DEFAULT_CODEOWNERS_CANDIDATES,
) -> Optional[Path]:
    """Resolve the first available CODEOWNERS file under one repository root."""
    for candidate in candidates:
        path = (root / candidate).resolve()
        if path.exists():
            return path
    return None


def load_owner_mapping_registry(path: Path) -> Tuple[List[Tuple[str, List[str]]], List[str]]:
    """Load and validate one tracked owner-mapping registry."""
    issues: List[str] = []
    entries: List[Tuple[str, List[str]]] = []
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        return entries, [f'Failed to parse owner registry {path.as_posix()}: {exc}']

    raw_rules = payload.get('rules')
    if not isinstance(raw_rules, list):
        return entries, ['Owner registry must define [[rules]] entries.']

    for index, rule in enumerate(raw_rules, start=1):
        if not isinstance(rule, dict):
            issues.append(f'Owner registry rule #{index} must be a table.')
            continue
        rule_mapping = mapping_or_empty(rule)
        pattern = str(rule_mapping.get('pattern', '')).strip()
        raw_owners = rule_mapping.get('owners')
        if not pattern:
            issues.append(f'Owner registry rule #{index} has empty pattern.')
            continue
        if not isinstance(raw_owners, list):
            issues.append(f'Owner registry rule #{index} must define owners as an array.')
            continue
        owners = [str(owner).strip() for owner in raw_owners if str(owner).strip()]
        if not owners:
            issues.append(f'Owner registry rule #{index} has no valid owners.')
            continue
        entries.append((pattern, owners))
    return entries, issues


def load_codeowners(path: Path) -> List[Tuple[str, List[str]]]:
    """Load one CODEOWNERS file into ordered owner-pattern entries."""
    entries: List[Tuple[str, List[str]]] = []
    for line in read_lines(path, encoding='utf-8'):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        parts = stripped.split()
        if len(parts) < _MIN_CODEOWNERS_COLUMNS:
            continue
        entries.append((parts[0], parts[1:]))
    return entries


def match_owner_pattern(pattern: str, rel: str) -> bool:
    """Return whether one owner pattern matches one repo-relative path."""
    candidate = str(rel or '').lstrip('/')
    normalized = str(pattern or '').strip()
    if normalized.startswith('/'):
        normalized = normalized[1:]
    if normalized.endswith('/'):
        normalized = normalized.rstrip('/') + '/**'
    return matches_path_glob(candidate, normalized)


def resolve_owners(
    rel: str,
    entries: Sequence[Tuple[str, Sequence[str]]],
) -> List[str]:
    """Resolve owners for one repo-relative path from ordered owner-pattern entries."""
    matched: List[str] = []
    for pattern, owners in entries:
        if match_owner_pattern(pattern, rel):
            matched = [str(owner).strip() for owner in owners if str(owner).strip()]
    return matched


def resolve_owner_entries(
    root: Path,
    *,
    codeowners_candidates: Sequence[str] = DEFAULT_CODEOWNERS_CANDIDATES,
) -> Tuple[List[Tuple[str, List[str]]], Optional[str], List[str]]:
    """Resolve canonical owner entries from registry first, then CODEOWNERS fallback."""
    issues: List[str] = []
    registry_path = root / OWNER_MAPPING_POLICY_PATH
    if registry_path.exists():
        entries, parse_issues = load_owner_mapping_registry(registry_path)
        issues.extend(parse_issues)
        if entries:
            return entries, format_path(registry_path, root), issues

    codeowners_path = resolve_codeowners_path(root, candidates=codeowners_candidates)
    if codeowners_path:
        entries = load_codeowners(codeowners_path)
        return entries, format_path(codeowners_path, root), issues
    return [], None, issues
