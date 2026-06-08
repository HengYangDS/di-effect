"""Documentation registry relation-integrity governance runtime.

Responsibility: validate DocOS subject-authority relation metadata.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused tests.
Boundary: registry relation validation plus report emission only; CLI parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import defaultdict
from pathlib import Path
from typing import Any

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.docs.artifacts.fact_ledger import build_fact_ledger_payload
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_NON_CANONICAL_STATUSES = {'archived', 'deprecated', 'superseded'}
_NON_CANONICAL_AUTHORITIES = {'derived', 'historical'}

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the registry relation-integrity workflow."""
    registry = Path(args.registry)
    violations = check_relation_integrity(repo_root(), registry_path=registry)
    return emit_issue_check(
        'DocOS relation integrity',
        registry,
        collect_issues=lambda _registry: violations,
        rows=(('Registry', registry.as_posix()),),
        hint='fix registry subject authority and relation metadata',
    )


def check_relation_integrity(
    root: Path,
    *,
    registry_path: Path = DEFAULT_REGISTRY,
) -> list[str]:
    """Return DocOS relation-integrity violations for one registry."""
    ledger = build_fact_ledger_payload(root, registry_path=registry_path)
    entries = {str(entry.get('path', '')): entry for entry in ledger.get('entries', [])}
    errors: list[str] = []
    errors.extend(_ledger_issue_messages(ledger.get('issues', [])))
    errors.extend(_canonical_owner_messages(entries))
    errors.extend(_supersession_symmetry_messages(ledger.get('relation_edges', [])))
    return sorted(errors)


# ============================================================================
# Private Helpers
# ============================================================================


def _ledger_issue_messages(issues: object) -> list[str]:
    messages: list[str] = []
    for issue in issues if isinstance(issues, list) else []:
        if not isinstance(issue, dict):
            continue
        kind = issue.get('kind')
        if kind == 'missing_document':
            messages.append('{}: registered document is missing'.format(issue.get('path', '')))
        elif kind == 'unregistered_relation_target':
            messages.append(
                '{}: relation {} target {} is not registered'.format(
                    issue.get('source', ''),
                    issue.get('relation', ''),
                    issue.get('target', ''),
                )
            )
        elif kind == 'missing_relation_target':
            messages.append(
                '{}: relation {} target {} is missing on disk'.format(
                    issue.get('source', ''),
                    issue.get('relation', ''),
                    issue.get('target', ''),
                )
            )
        elif kind == 'duplicate_canonical_subject':
            messages.append(
                'subject {} has multiple canonical owners: {}'.format(
                    issue.get('subject', ''),
                    ', '.join(string_sequence(issue.get('owners'))),
                )
            )
    return messages


def _canonical_owner_messages(entries: dict[str, dict[str, Any]]) -> list[str]:
    messages: list[str] = []
    for path, entry in entries.items():
        subjects = string_sequence(entry.get('canonical_for'))
        if not subjects:
            continue
        status = str(entry.get('status', '')).strip().lower()
        authority = str(entry.get('authority', '')).strip().lower()
        if status in _NON_CANONICAL_STATUSES:
            messages.append(f'{path}: canonical_for is not allowed when status is {status}')
        if authority in _NON_CANONICAL_AUTHORITIES:
            messages.append(f'{path}: canonical_for is not allowed when authority is {authority}')
    return messages


def _supersession_symmetry_messages(relation_edges: object) -> list[str]:
    if not isinstance(relation_edges, list):
        return []
    by_relation: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for edge in relation_edges:
        if not isinstance(edge, dict):
            continue
        relation = str(edge.get('relation', ''))
        source = str(edge.get('source', ''))
        target = _target_file(str(edge.get('target', '')))
        if relation and source and target:
            by_relation[relation].add((source, target))

    messages: list[str] = []
    for source, target in sorted(by_relation['supersedes']):
        if (target, source) not in by_relation['superseded_by']:
            messages.append(
                f'{source}: supersedes {target} without matching superseded_by on target'
            )
    for source, target in sorted(by_relation['superseded_by']):
        if (target, source) not in by_relation['supersedes']:
            messages.append(
                f'{source}: superseded_by {target} without matching supersedes on target'
            )
    return messages


def _target_file(target: str) -> str:
    return target.split('#', 1)[0]
