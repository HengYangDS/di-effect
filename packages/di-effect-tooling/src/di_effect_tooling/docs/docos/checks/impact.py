"""DocOS impacted-document validation."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from datetime import date
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.docos.runtime.history import resolve_last_modified_resolver

# ============================================================================
# Types and Constants
# ============================================================================

LastModifiedResolver = Callable[[str, Path], Optional[date]]
_AFFECTED_RE = re.compile(r'^affected_doc_ids:\s*(.+?)\s*$', re.M)

# ============================================================================
# Public API
# ============================================================================


def check_doc_impact(
    *,
    root: Path,
    changes_dir: str = 'openspec/changes',
    last_modified_resolver: Optional[LastModifiedResolver] = None,
) -> Dict[str, object]:
    """Validate that OpenSpec affected docs are present and newer than their proposals."""
    resolver = resolve_last_modified_resolver(last_modified_resolver)
    violations: List[str] = []
    checked = 0
    for proposal in sorted((root / changes_dir).glob('*/proposal.md')):
        proposal_rel = proposal.relative_to(root).as_posix()
        proposal_date = resolver(proposal_rel, root)
        for doc_path in _affected_doc_ids(proposal):
            checked += 1
            target = root / doc_path
            if not target.is_file():
                violations.append(f'{doc_path}: affected document not found')
                continue
            doc_date = resolver(doc_path, root)
            if proposal_date is None or doc_date is None:
                continue
            if doc_date < proposal_date:
                violations.append(
                    f'{doc_path}: last modified {doc_date.isoformat()} before proposal {proposal_date.isoformat()}'
                )
    return {'checked': checked, 'violations': violations}


# ============================================================================
# Private Helpers
# ============================================================================


def _affected_doc_ids(proposal: Path) -> List[str]:
    content = read_text(proposal, encoding='utf-8')
    match = _AFFECTED_RE.search(content)
    if match is None:
        return []
    raw = match.group(1).strip()
    try:
        parsed = ast.literal_eval(raw)
    except (SyntaxError, ValueError):
        parsed = []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed if str(item)]
