"""Validate navigation and path guidance in live repository documents."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Match
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
LINK_TARGETS: Tuple[str, ...] = (
    'AGENTS.md',
    'README.md',
    'docs/README.md',
    'docs/portal/README.md',
    'docs/guides/design/design-style-guide.md',
    'docs/guides/reference/runbook-registry.md',
    'docs/operations/registry-guide.md',
    'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md',
    'docs/planning/ecosystem/eco-005-ecosystem-plan-appendix.md',
    'rules/README.md',
    'skills/README.md',
    'openspec/changes/README.md',
    'tools/README.md',
    'tools/agentic/README.md',
    'tools/autonomy/README.md',
    'tools/data_map/README.md',
    'tools/likec4/README.md',
    'tools/mcp/README.md',
    'tools/youtrack/README.md',
    'examples/README.md',
    'examples/reference.md',
    'examples/cdc_and_pit/README.md',
    'examples/data_ingestion/README.md',
    'examples/dsl_and_pipelines/README.md',
    'examples/orchestration/README.md',
    'examples/quant_scenarios/README.md',
)
LEGACY_PATH_TARGETS: Tuple[str, ...] = (
    *LINK_TARGETS,
    'docs/_generated/quality_tooling_inventory.md',
    'openspec/specs/document-lifecycle/spec.md',
)
HOST_PATH_TARGETS: Tuple[str, ...] = (
    *LEGACY_PATH_TARGETS,
    'docs/guides/reference/documentation-style-guide.md',
)
LOCAL_LINK_RE = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
INLINE_CODE_RE = re.compile(r'`([^`\n]+)`')
FORBIDDEN_LEGACY_PATH_RE = re.compile(r'(?<![A-Za-z0-9_.-])docs/ssot(?=[/\\` \t\r\n:;,.!?-]|$)')
HOST_ABSOLUTE_PATH_RE = re.compile(
    r'(?P<path>(?<![A-Za-z0-9])(?:[A-Za-z]:[\\/][^\s`<>()\[\]]+)|(?:file:///(?:Users|home)/[^\s`<>()\[\]]+)|(?<![:\w])/(?:Users|home)/[^\s`<>()\[\]]+)'
)
LINK_REQUIRED_PREFIXES = (
    '.config/',
    'docs/',
    'examples/',
    'openspec/',
    'packages/',
    'rules/',
    'scripts/',
    'skills/',
    'tests/',
    'tools/',
)
LINK_REQUIRED_FILES = (
    '.pre-commit-config.yaml',
    'AGENTS.md',
    'NOTICE.md',
)
COMMAND_CODE_PREFIXES = (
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
NAVIGATION_CUES = (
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
ALLOWED_LEGACY_CONTEXT_TOKENS = (
    'historical',
    'legacy',
    'archive',
    'archived',
    '迁移',
    '历史',
    '旧',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate navigation and path guidance in tracked markdown documents.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional markdown files or directories to scan instead of the default guidance scope.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the doc path guidance check."""
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _scan_targets(root: Path, *, targets: Sequence[str]) -> List[Path]:
    """Return unique guidance documents to validate."""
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


def _collect_issues(
    root: Path,
    *,
    targets: Optional[Sequence[str]] = None,
    link_targets: Optional[Sequence[str]] = None,
    legacy_targets: Optional[Sequence[str]] = None,
    host_path_targets: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect broken navigation and stale path-guidance issues."""
    issues: List[str] = []
    active_link_targets = (
        tuple(targets) if targets is not None else tuple(link_targets or LINK_TARGETS)
    )
    active_legacy_targets = (
        tuple(targets) if targets is not None else tuple(legacy_targets or LEGACY_PATH_TARGETS)
    )
    active_host_targets = (
        tuple(targets) if targets is not None else tuple(host_path_targets or HOST_PATH_TARGETS)
    )

    for path in _scan_targets(root, targets=active_link_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_link_issues(root, path, rel))
        issues.extend(_collect_inline_path_issues(root, path, rel))

    for path in _scan_targets(root, targets=active_legacy_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_legacy_path_issues(path, rel))
    for path in _scan_targets(root, targets=active_host_targets):
        rel = path.relative_to(root).as_posix()
        issues.extend(_collect_host_path_issues(path, rel))
    return issues


def _collect_link_issues(root: Path, path: Path, rel: str) -> List[str]:
    """Collect broken local markdown links from one document."""
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_text(path, encoding='utf-8-sig').splitlines(), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in LOCAL_LINK_RE.finditer(line):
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
            issues.append(
                '{0}:{1}: broken local link target {2!r}'.format(rel, line_no, destination)
            )
    return issues


def _collect_inline_path_issues(root: Path, path: Path, rel: str) -> List[str]:
    """Collect unlinked concrete repo paths from one document."""
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_text(path, encoding='utf-8-sig').splitlines(), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in INLINE_CODE_RE.finditer(line):
            token = str(match.group(1)).strip()
            if _is_linked_code_span(line, match):
                continue
            if not _looks_like_guidance_path(token, line):
                continue
            if _contains_placeholder(token):
                continue
            if token.startswith('var/'):
                continue
            resolved = _resolve_existing_path(root, path, token)
            if resolved is not None:
                issues.append(
                    '{0}:{1}: concrete repo path {2!r} must be a markdown link'.format(
                        rel,
                        line_no,
                        token,
                    )
                )
                continue
            if token.startswith('docs/ssot'):
                issues.append('{0}:{1}: stale legacy repo path {2!r}'.format(rel, line_no, token))
    return issues


def _collect_legacy_path_issues(path: Path, rel: str) -> List[str]:
    """Collect stale legacy path references outside explicit historical context."""
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_text(path, encoding='utf-8-sig').splitlines(), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        masked_line = _mask_command_like_legacy_code_spans(line)
        if FORBIDDEN_LEGACY_PATH_RE.search(masked_line) is None:
            continue
        if _allows_legacy_context(masked_line):
            continue
        issues.append(
            '{0}:{1}: stale legacy path root "docs/ssot" in live guidance'.format(rel, line_no)
        )
    return issues


def _collect_host_path_issues(path: Path, rel: str) -> List[str]:
    """Collect host-specific absolute filesystem paths from tracked docs."""
    issues: List[str] = []
    in_fence = False
    for line_no, line in enumerate(read_text(path, encoding='utf-8-sig').splitlines(), 1):
        if line.startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in HOST_ABSOLUTE_PATH_RE.finditer(line):
            host_path = str(match.group('path')).rstrip('.,:;!?')
            issues.append(
                '{0}:{1}: host-specific absolute path {2!r} is not allowed in tracked docs'.format(
                    rel,
                    line_no,
                    host_path,
                )
            )
    return issues


def _is_external_destination(destination: str) -> bool:
    """Return whether one markdown link destination is external or anchor-only."""
    return destination.startswith(('#', 'http://', 'https://', 'mailto:', '<'))


def _normalize_destination(destination: str) -> str:
    """Strip anchor suffixes and local titles from one markdown destination."""
    candidate = destination.split(maxsplit=1)[0].strip()
    if candidate.startswith('<') and candidate.endswith('>'):
        candidate = candidate[1:-1].strip()
    return candidate.split('#', maxsplit=1)[0].strip()


def _contains_placeholder(token: str) -> bool:
    """Return whether one token is a placeholder or glob pattern."""
    return any(marker in token for marker in ('<', '>', '*'))


def _looks_like_guidance_path(token: str, line: str) -> bool:
    """Return whether one inline-code token looks like repo path guidance."""
    if ' ' in token or not token:
        return False
    if token.startswith(COMMAND_CODE_PREFIXES):
        return False
    if token in LINK_REQUIRED_FILES:
        return True
    if any(token.startswith(prefix) for prefix in LINK_REQUIRED_PREFIXES):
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
    """Resolve one candidate against doc-relative and repo-relative locations."""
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
    """Return whether one inline-code span is already wrapped in a markdown link."""
    start, end = match.span()
    return start > 0 and line[start - 1] == '[' and line[end:].startswith('](')


def _mask_command_like_legacy_code_spans(line: str) -> str:
    """Hide legacy-root mentions inside command examples before prose validation."""

    def replace(match: Match[str]) -> str:
        token = str(match.group(1)).strip()
        if 'docs/ssot' in token and _is_command_like_code_span(token):
            return '`command`'
        return str(match.group(0))

    return INLINE_CODE_RE.sub(replace, line)


def _is_command_like_code_span(token: str) -> bool:
    """Return whether one inline-code token is a command example."""
    stripped = token.strip()
    if ' ' not in stripped:
        return False
    head = stripped.split(maxsplit=1)[0]
    return head.startswith((*COMMAND_CODE_PREFIXES, './', '../', '--')) or head.endswith('.py')


def _line_has_navigation_cue(line: str) -> bool:
    """Return whether one line is describing a navigation or location surface."""
    lower_line = line.lower()
    return any(cue in lower_line for cue in NAVIGATION_CUES)


def _allows_legacy_context(line: str) -> bool:
    """Return whether one legacy path mention is explicitly historical."""
    lower_line = line.lower()
    return any(token in lower_line for token in ALLOWED_LEGACY_CONTEXT_TOKENS)


def _resolve_cli_targets(root: Path, paths: Sequence[str]) -> List[str]:
    """Resolve explicit CLI paths to existing repo-relative markdown files."""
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


def _collect_scoped_issues(root: Path, targets: Sequence[str]) -> List[str]:
    """Collect issues for explicit paths while preserving default target coverage tiers."""
    link_defaults = frozenset(LINK_TARGETS)
    legacy_defaults = frozenset(LEGACY_PATH_TARGETS)
    host_defaults = frozenset(HOST_PATH_TARGETS)
    link_targets: List[str] = []
    legacy_targets: List[str] = []
    host_targets: List[str] = []
    for target in targets:
        if target in link_defaults:
            link_targets.append(target)
        if target in legacy_defaults:
            legacy_targets.append(target)
        if target in host_defaults:
            host_targets.append(target)
    return _collect_issues(
        root,
        link_targets=link_targets,
        legacy_targets=legacy_targets,
        host_path_targets=host_targets,
    )


def _run(args: SimpleNamespace) -> int:
    """Execute the doc path guidance check."""
    root = repo_root()
    raw_paths = [str(path) for path in args.paths] if args.paths else []
    targets = _resolve_cli_targets(root, raw_paths)
    issues = _collect_scoped_issues(root, targets) if raw_paths else _collect_issues(root)
    if issues:
        emit_check_failure_report(
            'Doc path guidance',
            issues=issues,
            hint='use markdown links for repo paths and avoid stale or host-specific path references',
        )
        return 1
    emit_check_success('Doc path guidance')
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
