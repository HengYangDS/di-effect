"""Documentation corpus uniqueness check runtime."""

# ============================================================================
# Imports
# ============================================================================

from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict
from typing import List
from typing import Pattern
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.repo.docs.quality import uniqueness as uniqueness_policy

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = Path(str(uniqueness_policy.DOC_UNIQUENESS_DEFAULT_ROOT))
DEFAULT_THRESHOLD = float(uniqueness_policy.DOC_UNIQUENESS_DEFAULT_THRESHOLD)
DEFAULT_MAX_PAIRS = int(uniqueness_policy.DOC_UNIQUENESS_DEFAULT_MAX_PAIRS)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    seen: Dict[str, Tuple[Path, str]] = {}
    findings: List[str] = []
    max_pairs = int(getattr(args, 'max_pairs', DEFAULT_MAX_PAIRS))
    threshold = float(getattr(args, 'threshold', DEFAULT_THRESHOLD))
    min_length_ratio = float(uniqueness_policy.DOC_UNIQUENESS_MIN_LENGTH_RATIO)
    code_fence_re = uniqueness_policy.DOC_UNIQUENESS_CODE_FENCE_RE
    link_re = uniqueness_policy.DOC_UNIQUENESS_LINK_RE
    space_re = uniqueness_policy.DOC_UNIQUENESS_SPACE_RE
    for path in selected_markdown_paths(
        getattr(args, 'paths', None), default_root=Path(str(getattr(args, 'root', DEFAULT_ROOT)))
    ):
        if _is_skipped_path(path):
            continue
        try:
            normalized = _normalize_text(
                read_text(path, encoding='utf-8'),
                code_fence_re=code_fence_re,
                link_re=link_re,
                space_re=space_re,
            )
        except OSError:
            continue
        if not normalized:
            continue
        matched = _first_duplicate_match(
            seen,
            path,
            normalized,
            threshold=threshold,
            min_length_ratio=min_length_ratio,
        )
        if matched:
            findings.append(matched)
            if len(findings) >= max_pairs:
                break
            continue
        seen[path.as_posix()] = (path, normalized)
    if getattr(args, 'warn_only', False):
        findings = []
    return emit_findings(
        'Doc uniqueness', findings, hint='merge duplicate docs or tighten document scope'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _is_skipped_path(path: Path) -> bool:
    rel = path.as_posix()
    if path.name in uniqueness_policy.DOC_UNIQUENESS_SKIP_FILENAMES:
        return True
    return any(token in rel for token in uniqueness_policy.DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS)


def _normalize_text(
    content: str,
    *,
    code_fence_re: Pattern[str],
    link_re: Pattern[str],
    space_re: Pattern[str],
) -> str:
    without_code = code_fence_re.sub(' ', content)
    without_link_targets = link_re.sub(r'\1', without_code)
    return space_re.sub(' ', without_link_targets).strip()


def _first_duplicate_match(
    seen: Dict[str, Tuple[Path, str]],
    path: Path,
    normalized: str,
    *,
    threshold: float,
    min_length_ratio: float,
) -> str:
    for first_path, first_normalized in seen.values():
        if first_normalized == normalized:
            return f'exact duplicate: {first_path} <-> {path}'
        if _length_ratio(first_normalized, normalized) < min_length_ratio:
            continue
        if SequenceMatcher(None, first_normalized, normalized).ratio() >= threshold:
            return f'near duplicate: {first_path} <-> {path}'
    return ''


def _length_ratio(left: str, right: str) -> float:
    longest = max(len(left), len(right))
    if not longest:
        return 1.0
    return float(min(len(left), len(right))) / float(longest)
