"""Documentation path-guidance governance runtime.

Responsibility: validate repository-document navigation and path-guidance references.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: document scanning plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Match
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.policy.contracts.root_guidance import ROOT_GUIDANCE_DOC_TARGETS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

LINK_TARGETS: Tuple[str, ...] = tuple(
    dict.fromkeys(
        (
            *ROOT_GUIDANCE_DOC_TARGETS,
            'docs/README.md',
            'docs/portal/README.md',
            'docs/guides/design/design-style-guide.md',
            'docs/guides/reference/runbook-registry.md',
            'docs/operations/registry-guide.md',
            'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md',
            'docs/planning/ecosystem/eco-005-ecosystem-plan-appendix.md',
            'openspec/changes/README.md',
            'tools/agentic/README.md',
            'tools/autonomy/README.md',
            'tools/data_map/README.md',
            'tools/likec4/README.md',
            'tools/mcp/README.md',
            'examples/reference.md',
            'examples/cdc_and_pit/README.md',
            'examples/data_ingestion/README.md',
            'examples/dsl_and_pipelines/README.md',
            'examples/orchestration/README.md',
            'examples/quant_scenarios/README.md',
        )
    )
)
STALE_PATH_TARGETS: Tuple[str, ...] = (
    *LINK_TARGETS,
    'docs/_generated/quality_tooling_inventory.md',
    'openspec/specs/document-lifecycle/spec.md',
)
HOST_PATH_TARGETS: Tuple[str, ...] = (
    *STALE_PATH_TARGETS,
    'docs/guides/reference/documentation-style-guide.md',
)
_LOCAL_LINK_RE = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
_INLINE_CODE_RE = re.compile(r'`([^`\n]+)`')
_FORBIDDEN_STALE_PATH_RE = re.compile(r'(?<![A-Za-z0-9_.-])docs/ssot(?=[/\\` \t\r\n:;,.!?-]|$)')
_HOST_ABSOLUTE_PATH_RE = re.compile(
    r'(?P<path>(?<![A-Za-z0-9])(?:[A-Za-z]:[\\/][^\s`<>()\[\]]+)|(?:file:///(?:Users|home)/[^\s`<>()\[\]]+)|(?<![:\w])/(?:Users|home)/[^\s`<>()\[\]]+)'
)
_LINK_REQUIRED_PREFIXES = (
    '.config/',
    '.githooks/',
    'docs/',
    'examples/',
    'openspec/',
    'packages/',
    'rules/',
    'skills/',
    'tests/',
    'tools/',
)
_LINK_REQUIRED_FILES = (
    '.pre-commit-config.yaml',
    'AGENTS.md',
    'NOTICE.md',
)
_COMMAND_CODE_PREFIXES = (
    'di-effect',
    '/opsx:',
    'codespell',
    'curl',
    'docker',
    'just',
    'lychee',
    'mypy',
    'openspec',
    'pip',
    'pre-commit',
    'python',
    'ruff',
    'uv',
)
_NAVIGATION_CUES = (
    'see ',
    'path:',
    'location:',
    'entry point',
    'entrypoint',
    'root-level',
    'main index',
    'api reference',
    'portal guide',
    'command registry',
)
_ALLOWED_HISTORICAL_CONTEXT_TOKENS = (
    'historical',
    'former',
    'archive',
    'archived',
    'migration',
    'transitional',
    'superseded',
)

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the doc path-guidance workflow."""
    root = repo_root()
    raw_paths = string_sequence(args.paths)
    targets = _resolve_cli_targets(root, raw_paths)
    issues = (
        _collect_scoped_path_guidance_issues(root, targets)
        if raw_paths
        else _collect_path_guidance_issues(root)
    )
    return emit_issue_check(
        'Doc path guidance',
        root,
        collect_issues=lambda _root: issues,
        hint='use markdown links for repo paths and avoid stale or host-specific path references',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _scan_targets(root: Path, *, targets: Sequence[str]) -> List[Path]:
    paths: List[Path] = []
    seen = set()
    for pattern in tuple(targets):
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)


def _collect_path_guidance_issues(
    root: Path,
    *,
    targets: Optional[Sequence[str]] = None,
    link_targets: Optional[Sequence[str]] = None,
    stale_path_targets: Optional[Sequence[str]] = None,
    host_path_targets: Optional[Sequence[str]] = None,
) -> List[str]:
    issues: List[str] = []
    active_link_targets = (
        tuple(targets) if targets is not None else tuple(link_targets or LINK_TARGETS)
    )
    active_stale_path_targets = (
        tuple(targets) if targets is not None else tuple(stale_path_targets or STALE_PATH_TARGETS)
    )
    active_host_targets = (
        tuple(targets) if targets is not None else tuple(host_path_targets or HOST_PATH_TARGETS)
    )

    for path in _scan_targets(root, targets=active_link_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_link_issues(root, path, rel))
        issues.extend(_collect_inline_path_issues(root, path, rel))

    for path in _scan_targets(root, targets=active_stale_path_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_stale_path_issues(path, rel))
    for path in _scan_targets(root, targets=active_host_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_host_path_issues(path, rel))
    return issues


def _collect_link_issues(root: Path, path: Path, rel: str) -> List[str]:
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in _LOCAL_LINK_RE.finditer(line):
            destination = str(match.group(1)).strip()
            if _is_external_destination(destination):
                continue
            candidate = _normalize_destination(destination)
            if not candidate:
                continue
            if _contains_placeholder(candidate):
                continue
            if _resolve_existing_path(root, path, candidate) is not None:
                continue
            issues.append(f'{rel}:{line_no}: broken local link target {destination!r}')
    return issues


def _collect_inline_path_issues(root: Path, path: Path, rel: str) -> List[str]:
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in _INLINE_CODE_RE.finditer(line):
            issue = _inline_path_issue(
                root,
                path=path,
                rel=rel,
                line_no=line_no,
                line=line,
                match=match,
            )
            if issue is not None:
                issues.append(issue)
    return issues


def _inline_path_issue(
    root: Path,
    *,
    path: Path,
    rel: str,
    line_no: int,
    line: str,
    match: Match[str],
) -> Optional[str]:
    token = str(match.group(1)).strip()
    if _is_linked_code_span(line, match) or not _looks_like_guidance_path(token, line):
        return None
    if _contains_placeholder(token) or token.startswith('var/'):
        return None
    if _resolve_existing_path(root, path, token) is not None:
        return f'{rel}:{line_no}: concrete repo path {token!r} must be a markdown link'
    if token.startswith('docs/ssot'):
        return f'{rel}:{line_no}: stale noncanonical repo path {token!r}'
    return None


def _collect_stale_path_issues(path: Path, rel: str) -> List[str]:
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        masked_line = _mask_command_like_stale_code_spans(line)
        if _FORBIDDEN_STALE_PATH_RE.search(masked_line) is None:
            continue
        if _allows_historical_context(masked_line):
            continue
        issues.append(f'{rel}:{line_no}: stale noncanonical path root "docs/ssot" in live guidance')
    return issues


def _collect_host_path_issues(path: Path, rel: str) -> List[str]:
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in _HOST_ABSOLUTE_PATH_RE.finditer(line):
            host_path = str(match.group('path')).rstrip('.,:;!?')
            issues.append(
                f'{rel}:{line_no}: host-specific absolute path {host_path!r} is not allowed in tracked docs'
            )
    return issues


def _is_external_destination(destination: str) -> bool:
    return destination.startswith(('#', 'http://', 'https://', 'mailto:', '<'))


def _normalize_destination(destination: str) -> str:
    candidate = destination.split(maxsplit=1)[0].strip()
    if candidate.startswith('<') and candidate.endswith('>'):
        candidate = candidate[1:-1].strip()
    return candidate.split('#', maxsplit=1)[0].strip()


def _contains_placeholder(token: str) -> bool:
    return any(marker in token for marker in ('<', '>', '*'))


def _looks_like_guidance_path(token: str, line: str) -> bool:
    if ' ' in token or not token:
        return False
    if token.startswith(_COMMAND_CODE_PREFIXES):
        return False
    if token in _LINK_REQUIRED_FILES:
        return True
    if any(token.startswith(prefix) for prefix in _LINK_REQUIRED_PREFIXES):
        return True
    if token.startswith('var/'):
        return True
    if '/' in token:
        return False
    return _line_has_navigation_cue(line) and Path(token).suffix in {
        '.json',
        '.md',
        '.py',
        '.rst',
        '.toml',
        '.txt',
        '.yaml',
        '.yml',
    }


def _resolve_existing_path(root: Path, doc_path: Path, candidate: str) -> Optional[Path]:
    root_resolved = root.resolve()
    for probe in (doc_path.parent / candidate, root / candidate):
        try:
            resolved = probe.resolve()
            resolved.relative_to(root_resolved)
        except OSError:
            continue
        except ValueError:
            continue
        if resolved.exists():
            return resolved
    return None


def _is_linked_code_span(line: str, match: Match[str]) -> bool:
    start, end = match.span()
    if start <= 0 or line[start - 1] != '[':
        return False
    suffix = line[end:]
    return suffix.startswith('](') or re.match(r'^\]\[[^\]]+\]', suffix) is not None


def _mask_command_like_stale_code_spans(line: str) -> str:
    def replace(match: Match[str]) -> str:
        """Regex replacement for masking."""
        token = str(match.group(1)).strip()
        if 'docs/ssot' in token and _is_command_like_code_span(token):
            return '`command`'
        return str(match.group(0))

    return _INLINE_CODE_RE.sub(replace, line)


def _is_command_like_code_span(token: str) -> bool:
    stripped = token.strip()
    if ' ' not in stripped:
        return False
    head = stripped.split(maxsplit=1)[0]
    return head.startswith((*_COMMAND_CODE_PREFIXES, './', '../', '--')) or head.endswith('.py')


def _line_has_navigation_cue(line: str) -> bool:
    lower_line = line.lower()
    return any(cue in lower_line for cue in _NAVIGATION_CUES)


def _allows_historical_context(line: str) -> bool:
    lower_line = line.lower()
    return any(token in lower_line for token in _ALLOWED_HISTORICAL_CONTEXT_TOKENS)


def _resolve_cli_targets(root: Path, paths: Sequence[str]) -> List[str]:
    root_resolved = root.resolve()
    targets: List[str] = []
    seen = set()
    for raw_path in paths:
        candidate = Path(raw_path)
        candidate = candidate if candidate.is_absolute() else root / candidate
        expanded = sorted(candidate.rglob('*.md')) if candidate.is_dir() else [candidate]
        for item in expanded:
            try:
                resolved = item.resolve()
                rel = resolved.relative_to(root_resolved).as_posix()
            except OSError:
                continue
            except ValueError:
                continue
            if not resolved.is_file() or resolved.suffix.lower() != '.md':
                continue
            if rel in seen:
                continue
            seen.add(rel)
            targets.append(rel)
    return targets


def _collect_scoped_path_guidance_issues(root: Path, targets: Sequence[str]) -> List[str]:
    link_defaults = frozenset(LINK_TARGETS)
    stale_path_defaults = frozenset(STALE_PATH_TARGETS)
    host_defaults = frozenset(HOST_PATH_TARGETS)
    link_targets: List[str] = []
    stale_path_targets: List[str] = []
    host_targets: List[str] = []
    for target in targets:
        if target in link_defaults:
            link_targets.append(target)
        if target in stale_path_defaults:
            stale_path_targets.append(target)
        if target in host_defaults:
            host_targets.append(target)
    return _collect_path_guidance_issues(
        root,
        link_targets=link_targets,
        stale_path_targets=stale_path_targets,
        host_path_targets=host_targets,
    )
