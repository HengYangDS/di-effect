"""Internal SSOT shadow signal collectors for refactor opportunities."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections import defaultdict
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Config
# ============================================================================

SSOT_SHADOW_DOC_EXCLUDE = {'README.md', 'INDEX.md'}
MARKDOWN_H1_RE = re.compile(r'^\s*#\s+(.+?)\s*$')

# ============================================================================
# Helpers
# ============================================================================


def _normalize_path(value: str) -> str:
    """Normalize path separators and trim."""
    return value.replace('\\', '/').lstrip('./').strip()


def _to_repo_relative(root: Path, path: Path) -> str:
    """Convert filesystem path to normalized repo-relative path when possible."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    return _normalize_path(rel.as_posix())


def _markdown_primary_heading_key(path: Path) -> Optional[str]:
    """Return normalized first markdown H1 heading, excluding front matter."""
    try:
        lines = read_text(path, encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return None
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index < len(lines) and lines[index].strip() == '---':
        index += 1
        while index < len(lines):
            if lines[index].strip() == '---':
                index += 1
                break
            index += 1
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line:
            continue
        match = MARKDOWN_H1_RE.match(line)
        if not match:
            continue
        heading = match.group(1)
        heading = re.sub(r'[`*_~<>\[\]\(\)]', ' ', heading)
        heading = re.sub(r'\s+', ' ', heading).strip().lower()
        return heading or None
    return None


def _slugify_shadow_key(value: str) -> str:
    """Build stable slug token for SSOT shadow keys."""
    token = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    return token or 'unknown'


def _collect_ssot_shadow_signals(root: Path) -> List[Dict[str, object]]:
    """Collect SSOT shadow-surface signals for docs naming overlaps."""
    ssot: Dict[str, List[str]] = defaultdict(list)
    other_docs: Dict[str, List[str]] = defaultdict(list)
    ssot_titles: Dict[str, List[str]] = defaultdict(list)
    other_titles: Dict[str, List[str]] = defaultdict(list)
    for path in iter_repo_paths_by_suffix(root, suffixes=('.md',)):
        rel = _to_repo_relative(root, path)
        if not rel:
            continue
        if rel.startswith('var/'):
            continue
        if not rel.startswith('docs/'):
            continue
        name = Path(rel).name
        if name in SSOT_SHADOW_DOC_EXCLUDE:
            continue
        title_key = _markdown_primary_heading_key(path)
        _SSOT_DOMAIN_PREFIXES = ('docs/architecture/', 'docs/guides/', 'docs/adr/', 'docs/dec/', 'docs/planning/')
        if rel.startswith(_SSOT_DOMAIN_PREFIXES):
            ssot[name].append(rel)
            if title_key:
                ssot_titles[title_key].append(rel)
        else:
            other_docs[name].append(rel)
            if title_key:
                other_titles[title_key].append(rel)

    signals: List[Dict[str, object]] = []
    overlap_names = sorted(set(ssot.keys()).intersection(other_docs.keys()))
    for name in overlap_names:
        ssot_paths = sorted(ssot.get(name, []))
        doc_paths = sorted(other_docs.get(name, []))
        overlap = len(ssot_paths) + len(doc_paths)
        if overlap < 3:
            continue
        score = min(22, 8 + overlap * 2)
        signals.append(
            {
                'key': '__domain__/docs-governance/ssot-shadow/{0}'.format(name.lower()),
                'path': None,
                'domain': 'docs-governance',
                'signal': 'ssot_shadow_surface',
                'score': score,
                'destructive_candidate': overlap >= 6,
                'details': {
                    'name': name,
                    'ssot_count': len(ssot_paths),
                    'docs_count': len(doc_paths),
                    'ssot_sample': ssot_paths[:4],
                    'docs_sample': doc_paths[:4],
                },
                'action': 'consolidate-ssot-authority',
            }
        )
    overlap_titles = sorted(set(ssot_titles.keys()).intersection(other_titles.keys()))
    for title_key in overlap_titles:
        ssot_paths = sorted(ssot_titles.get(title_key, []))
        doc_paths = sorted(other_titles.get(title_key, []))
        overlap = len(ssot_paths) + len(doc_paths)
        if overlap < 2:
            continue
        score = min(22, 7 + overlap * 3)
        signals.append(
            {
                'key': '__domain__/docs-governance/ssot-shadow-title/{0}'.format(
                    _slugify_shadow_key(title_key)
                ),
                'path': None,
                'domain': 'docs-governance',
                'signal': 'ssot_shadow_surface',
                'score': score,
                'destructive_candidate': overlap >= 5,
                'details': {
                    'title': title_key,
                    'ssot_count': len(ssot_paths),
                    'docs_count': len(doc_paths),
                    'ssot_sample': ssot_paths[:4],
                    'docs_sample': doc_paths[:4],
                },
                'action': 'consolidate-ssot-authority',
            }
        )
    return signals


markdown_primary_heading_key = _markdown_primary_heading_key
slugify_shadow_key = _slugify_shadow_key
collect_ssot_shadow_signals = _collect_ssot_shadow_signals
