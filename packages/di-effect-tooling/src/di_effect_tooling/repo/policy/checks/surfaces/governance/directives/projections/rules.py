"""Rules-projection helpers for agent-directive governance.

Responsibility: keep human rules projection checks fail-closed and reusable.
Usage: import from directive validators that require rules/agents/directives/active.md tokens.
Boundary: rules text token projection only; directive payload validation stays with each contract.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

DIRECTIVES_MD = Path('rules/agents/directives/active.md')

# ============================================================================
# Public API
# ============================================================================


def read_rules_projection(root: Path, issues: list[str]) -> str:
    """Return tracked agent-directive rules text, recording read issues."""
    path = root / DIRECTIVES_MD
    try:
        return read_text(path, encoding='utf-8')
    except OSError as exc:
        issues.append(f'{DIRECTIVES_MD.as_posix()}: unable to read directive rules: {exc}')
        return ''


def collect_active_directive_heading_issues(
    rel_path: Path,
    payload: Mapping[str, object],
    rules_text: str,
) -> list[str]:
    """Collect active directive identity projection issues."""
    issues: list[str] = []
    directive_id = payload.get('directive_id')
    revision = payload.get('revision')
    if not isinstance(directive_id, str) or not directive_id.strip():
        issues.append(f'{rel_path.as_posix()}: directive_id must be a non-empty string')
        return issues
    if type(revision) is not int:
        issues.append(f'{rel_path.as_posix()}: revision must be an integer')
        return issues
    expected_heading = f'### `{directive_id}` rev {revision}'
    if expected_heading not in rules_text:
        issues.append(
            f'{rel_path.as_posix()}: rules/agents/directives/active.md is missing active directive heading {expected_heading!r}'
        )
    return issues


def collect_missing_rules_projection_issues(
    rel_path: Path,
    *,
    projection_name: str,
    required_tokens: Sequence[str],
    rules_text: str,
) -> list[str]:
    """Return one issue when rules text does not project every required token."""
    normalized_rules_text = rules_text.lower()
    if all(token.lower() in normalized_rules_text for token in required_tokens):
        return []
    return [
        f'{rel_path.as_posix()}: rules/agents/directives/active.md is missing {projection_name} projection'
    ]


def rules_projection_text(title: str, required_tokens: Sequence[str]) -> str:
    """Return minimal rules text that projects all required tokens."""
    return f'- {title}: {" ".join(required_tokens)}.\n'
