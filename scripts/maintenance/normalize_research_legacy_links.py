"""Normalize legacy documentation links to the current semantic file layout.

Responsibility: Rewrite repo-local legacy markdown links after structure
consolidation, semantic renames, and research category flattening.
Usage: Run as ``python -m scripts.maintenance.normalize_research_legacy_links``.
Boundary: Repository-local markdown rewrites only; no network or subprocess usage.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Match
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = repo_root()

PATH_TOKEN_RE = re.compile(r'(?P<path>(?:\.\./|\./)?[A-Za-z0-9_./-]+\.md(?:#[A-Za-z0-9._-]+)?)')

DEFAULT_PATHS = (
    Path('docs'),
    Path('examples'),
    Path('README.md'),
)
DOC_REDIRECTS_PATH = Path('docs/_meta/redirects.toml')

EXPLICIT_REPO_MAPPINGS: Tuple[Tuple[str, str], ...] = (
    ('docs/studies/vendors/README.md', 'docs/studies/vendors/index.md'),
    ('docs/studies/platform/README.md', 'docs/studies/platform/index.md'),
    ('docs/guides/design/02_1_PAGE_LAYOUT.md', 'docs/guides/design/design-style-guide.md'),
    (
        'docs/guides/design/04_2_MERMAID_DIAGRAM_RULES.md',
        'docs/guides/design/design-style-guide.md',
    ),
    ('docs/guides/design/05_3_TABLE_RULES.md', 'docs/guides/design/design-style-guide.md'),
    ('docs/guides/design/06_4_CONTENT_BLOCKS.md', 'docs/guides/design/design-style-guide.md'),
    ('docs/guides/design/07_5_CODE_BLOCKS.md', 'docs/guides/design/design-style-guide.md'),
    (
        'docs/guides/design/08_6_ADR_DOCUMENT_STANDARDS.md',
        'docs/guides/design/design-style-guide.md',
    ),
    (
        'docs/guides/design/09_7_ARCHITECTURE_DIAGRAM_PRINCIPLES.md',
        'docs/guides/design/design-style-guide.md',
    ),
    (
        'docs/guides/design/10_8_DOCUMENT_QUALITY_CHECKLIST.md',
        'docs/guides/design/design-style-guide.md',
    ),
    ('docs/guides/design/11_9_FAQ.md', 'docs/guides/design/design-style-guide.md'),
    (
        'docs/planning/00/04-full-picture-progress.md',
        'docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
    ),
    (
        'docs/planning/ecosystem/01-ecosystem-plan.md',
        'docs/planning/ecosystem/eco-001-ecosystem-plan.md',
    ),
    (
        'docs/planning/ecosystem/02-ssot-alignment-checklist.md',
        'docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md',
    ),
    (
        'docs/planning/ecosystem/03-closed-loop-checklist.md',
        'docs/planning/ecosystem/eco-003-closed-loop-checklist.md',
    ),
    (
        'docs/planning/ecosystem/04-full-picture-progress.md',
        'docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
    ),
    (
        'docs/planning/ecosystem/archive/07-enterprise-agentic-master-execution-plan.md',
        'docs/planning/ecosystem/archive/enterprise-agentic-master-execution-plan.md',
    ),
    (
        'docs/planning/ecosystem/archive/10-authority-lock-gitlab-single-master-plan.md',
        'docs/planning/ecosystem/archive/authority-lock-gitlab-single-master-plan.md',
    ),
)


@frozen
class _LegacyBucket:
    """Describe one flattened legacy research bucket."""

    old_dir: str
    prefix: str
    readme_actual: str


@frozen
class _LegacyTree:
    """Describe one research subtree that was flattened."""

    actual_root: str
    buckets: Tuple[_LegacyBucket, ...]
    root_aliases: Tuple[Tuple[str, str], ...] = ()


VENDOR_TREE = _LegacyTree(
    actual_root='docs/studies/vendors/dolphindb',
    root_aliases=(('executive_summary.md', 'executive-summary.md'),),
    buckets=(
        _LegacyBucket('01_fit_assessment', 'fit-assessment', 'fit-assessment-readme.md'),
        _LegacyBucket('02_poc_planning', 'poc-planning', 'poc-planning-readme.md'),
        _LegacyBucket('03_integration', 'integration', 'integration-readme-03.md'),
        _LegacyBucket('04_phase_execution', 'phase-execution', 'phase-execution-readme.md'),
        _LegacyBucket('05_technical', 'technical', 'technical-readme.md'),
        _LegacyBucket('06_templates', 'templates', 'templates-readme.md'),
        _LegacyBucket('07_optimization', 'optimization', 'optimization-readme.md'),
        _LegacyBucket('08_operations', 'operations', 'operations-readme.md'),
        _LegacyBucket('09_services', 'services', 'services-readme.md'),
        _LegacyBucket('10_monitoring', 'monitoring', 'monitoring-readme.md'),
        _LegacyBucket('11_integration', 'integration', 'integration-readme-11.md'),
        _LegacyBucket('12_scale', 'scale', 'scale-readme.md'),
        _LegacyBucket('13_export', 'export', 'export-readme.md'),
        _LegacyBucket('14_diagnostics', 'diagnostics', 'diagnostics-readme.md'),
        _LegacyBucket('90_references', 'references', 'references-readme.md'),
    ),
)

GOVERNANCE_TREE = _LegacyTree(
    actual_root='docs/studies/platform/governance',
    root_aliases=(('executive_summary.md', 'executive-summary.md'),),
    buckets=(
        _LegacyBucket('01_products', 'products', 'products-readme.md'),
        _LegacyBucket('02_quality', 'quality', 'quality-readme.md'),
        _LegacyBucket('03_operations', 'operations', 'operations-readme.md'),
        _LegacyBucket('04_release', 'release', 'release-readme.md'),
        _LegacyBucket('05_access', 'access', 'access-readme.md'),
        _LegacyBucket('06_sla', 'sla', 'sla-readme.md'),
        _LegacyBucket('07_compliance', 'compliance', 'compliance-readme.md'),
        _LegacyBucket('08_advanced', 'advanced', 'advanced-readme.md'),
        _LegacyBucket('09_observability', 'observability', 'observability-readme.md'),
        _LegacyBucket('10_advanced', 'advanced', 'advanced-readme-alt.md'),
        _LegacyBucket('11_cost', 'cost', 'cost-readme.md'),
        _LegacyBucket('12_audit', 'audit', 'audit-readme.md'),
        _LegacyBucket('13_delivery', 'delivery', 'delivery-readme.md'),
        _LegacyBucket('90_references', 'references', 'references-readme.md'),
    ),
)

LEGACY_TREES = (VENDOR_TREE, GOVERNANCE_TREE)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize legacy repo-local documentation links after structure changes.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to docs/examples/root readme).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only; do not modify files.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize legacy documentation links in markdown files."""
    args = SimpleNamespace(check=check, paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    markdown_files = _iter_markdown_files(args.paths)
    changed = _normalize_research_legacy_links(ROOT, markdown_files, check=args.check)
    if args.check:
        if changed:
            emit_line('Legacy research links need normalization:')
            for path in changed:
                emit_line(f'- {path.relative_to(ROOT).as_posix()}')
            return 1
        emit_line('Legacy research links already normalized.')
        return 0
    for path in changed:
        emit_line(f'Normalized {path.relative_to(ROOT).as_posix()}')
    return 0


# ============================================================================
# Public API
# ============================================================================


def _build_research_link_mappings(root: Path) -> Tuple[Dict[Path, Path], Dict[Path, Path]]:
    """Return legacy-to-actual target mappings and actual-to-legacy origins."""
    legacy_to_actual: Dict[Path, Path] = {}
    actual_to_legacy: Dict[Path, Path] = {}
    for old_rel, actual_rel in EXPLICIT_REPO_MAPPINGS:
        old_path = (root / old_rel).resolve()
        actual_path = (root / actual_rel).resolve()
        if actual_path.exists():
            legacy_to_actual[old_path] = actual_path
            actual_to_legacy[actual_path] = old_path
    _register_exact_doc_redirects(root, legacy_to_actual, actual_to_legacy)
    for tree in LEGACY_TREES:
        _register_tree(root, tree, legacy_to_actual, actual_to_legacy)
    return legacy_to_actual, actual_to_legacy


def _normalize_research_legacy_links(
    root: Path,
    markdown_files: Sequence[Path],
    *,
    check: bool = False,
) -> List[Path]:
    """Normalize documentation links across the provided markdown files."""
    legacy_to_actual, actual_to_legacy = _build_research_link_mappings(root)
    redirect_entries = load_redirect_entries(root / DOC_REDIRECTS_PATH)
    changed: List[Path] = []
    for path in markdown_files:
        file_path = path.resolve()
        original = read_text(file_path, encoding='utf-8')
        updated = _rewrite_research_legacy_links(
            original,
            current_file=file_path,
            legacy_to_actual=legacy_to_actual,
            actual_to_legacy=actual_to_legacy,
            redirect_entries=redirect_entries,
            repo_root=root.resolve(),
        )
        if updated == original:
            continue
        changed.append(file_path)
        if not check:
            write_text(file_path, updated, encoding='utf-8', newline='\n')
    return changed


def _rewrite_research_legacy_links(
    text: str,
    *,
    current_file: Path,
    legacy_to_actual: Dict[Path, Path],
    actual_to_legacy: Dict[Path, Path],
    redirect_entries: Sequence[Dict[str, str]] = (),
    repo_root: Optional[Path] = None,
) -> str:
    """Rewrite legacy documentation paths inside text."""
    current_file = current_file.resolve()
    repo_root = (repo_root or ROOT).resolve()
    legacy_origin = actual_to_legacy.get(current_file)

    def _replace(match: Match[str]) -> str:
        token = match.group('path')
        if token.startswith('//'):
            return token
        file_part, anchor = _split_anchor(token)
        resolved = _resolve_target(
            file_part=file_part,
            current_file=current_file,
            legacy_origin=legacy_origin,
            legacy_to_actual=legacy_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if resolved is None:
            return token
        rewritten = resolved + anchor
        return token if rewritten == token else rewritten

    return PATH_TOKEN_RE.sub(_replace, text)


# ============================================================================
# Helpers
# ============================================================================


def _iter_markdown_files(paths: Sequence[Path]) -> List[Path]:
    """Resolve markdown targets for normalization."""
    targets = list(paths or DEFAULT_PATHS)
    return resolve_doc_paths(ROOT, paths=targets, repo_root=ROOT, extensions=('.md',))


def _register_tree(
    root: Path,
    tree: _LegacyTree,
    legacy_to_actual: Dict[Path, Path],
    actual_to_legacy: Dict[Path, Path],
) -> None:
    """Register one flattened research tree."""
    actual_root = (root / tree.actual_root).resolve()
    for legacy_name, actual_name in tree.root_aliases:
        legacy_path = (actual_root / legacy_name).resolve()
        actual_path = (actual_root / actual_name).resolve()
        if actual_path.exists():
            legacy_to_actual[legacy_path] = actual_path
            actual_to_legacy.setdefault(actual_path, legacy_path)
    root_readme = (actual_root / 'README.md').resolve()
    if root_readme.exists():
        actual_to_legacy.setdefault(root_readme, root_readme)
    for bucket in tree.buckets:
        _register_bucket(actual_root, bucket, legacy_to_actual, actual_to_legacy)


def _register_bucket(
    actual_root: Path,
    bucket: _LegacyBucket,
    legacy_to_actual: Dict[Path, Path],
    actual_to_legacy: Dict[Path, Path],
) -> None:
    """Register legacy mappings for one bucket."""
    legacy_bucket = (actual_root / bucket.old_dir).resolve()
    actual_readme = (actual_root / bucket.readme_actual).resolve()
    if actual_readme.exists():
        legacy_readme = (legacy_bucket / 'README.md').resolve()
        legacy_to_actual[legacy_readme] = actual_readme
        actual_to_legacy[actual_readme] = legacy_readme
        for legacy_name in _extract_local_legacy_targets(actual_readme):
            actual_name = _bucket_actual_name(bucket.prefix, legacy_name)
            actual_file = (actual_root / actual_name).resolve()
            if not actual_file.exists():
                continue
            legacy_file = (legacy_bucket / legacy_name).resolve()
            legacy_to_actual[legacy_file] = actual_file
            actual_to_legacy.setdefault(actual_file, legacy_file)


def _register_exact_doc_redirects(
    root: Path,
    legacy_to_actual: Dict[Path, Path],
    actual_to_legacy: Dict[Path, Path],
) -> None:
    """Register exact Markdown redirects from the DocOS control-plane SSOT."""
    redirect_entries = load_redirect_entries(root / DOC_REDIRECTS_PATH)
    docs_root = (root / 'docs').resolve()
    for entry in redirect_entries:
        source = entry.get('from', '')
        if entry.get('match') != 'exact' or not source.endswith('.md'):
            continue
        target = resolve_redirect_target(source, redirect_entries)
        if target == source or not target.endswith('.md'):
            continue
        old_path = (docs_root / source).resolve()
        actual_path = (docs_root / target).resolve()
        if not actual_path.exists():
            continue
        legacy_to_actual[old_path] = actual_path
        actual_to_legacy.setdefault(actual_path, old_path)


def _extract_local_legacy_targets(path: Path) -> List[str]:
    """Return legacy same-bucket markdown targets referenced by a readme."""
    content = read_text(path, encoding='utf-8')
    targets = {
        _split_anchor(match.group('path'))[0]
        for match in PATH_TOKEN_RE.finditer(content)
        if _is_local_legacy_filename(_split_anchor(match.group('path'))[0])
    }
    return sorted(targets)


def _is_local_legacy_filename(token: str) -> bool:
    """Return True when token is a same-bucket legacy filename."""
    if '/' in token or '\\' in token:
        return False
    if token.startswith(('.', '..')):
        return False
    return token.lower().endswith('.md')


def _bucket_actual_name(prefix: str, legacy_name: str) -> str:
    """Translate an old bucket filename into the current semantic filename."""
    stem = Path(legacy_name).stem.replace('_', '-')
    return f'{prefix}-{stem}.md'


def _split_anchor(token: str) -> Tuple[str, str]:
    """Split a markdown path token into file and anchor parts."""
    file_part, separator, anchor = token.partition('#')
    if not separator:
        return token, ''
    return file_part, '#' + anchor


def _resolve_target(
    *,
    file_part: str,
    current_file: Path,
    legacy_origin: Optional[Path],
    legacy_to_actual: Dict[Path, Path],
    redirect_entries: Sequence[Dict[str, str]],
    repo_root: Path,
) -> Optional[str]:
    """Return the rewritten relative path for a legacy token."""
    current_target = _resolve_candidate_target(
        current_file,
        file_part,
        legacy_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )
    if current_target is not None:
        current_rel = Path(os.path.relpath(current_target, start=current_file.parent)).as_posix()
        if current_rel == file_part:
            return current_rel
    for base in _candidate_bases(current_file, legacy_origin):
        actual_target = _resolve_candidate_target(
            base,
            file_part,
            legacy_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if actual_target is None:
            continue
        return Path(os.path.relpath(actual_target, start=current_file.parent)).as_posix()
    return None


def _resolve_candidate_target(
    base_file: Path,
    file_part: str,
    legacy_to_actual: Dict[Path, Path],
    *,
    redirect_entries: Sequence[Dict[str, str]],
    repo_root: Path,
) -> Optional[Path]:
    """Resolve one candidate target from a base file context."""
    candidate = _resolve_candidate_path(
        base_file.parent / file_part,
        legacy_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )
    if candidate is not None:
        return candidate
    for trimmed in _iter_trimmed_parent_paths(file_part):
        candidate = _resolve_candidate_path(
            base_file.parent / trimmed,
            legacy_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if candidate is not None:
            return candidate
    return None


def _resolve_candidate_path(
    candidate: Path,
    legacy_to_actual: Dict[Path, Path],
    *,
    redirect_entries: Sequence[Dict[str, str]],
    repo_root: Path,
) -> Optional[Path]:
    """Resolve one candidate path using explicit mappings and the filesystem."""
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    actual_target = legacy_to_actual.get(resolved)
    if actual_target is not None:
        return actual_target
    redirect_target = _resolve_doc_redirect_path(repo_root, resolved, redirect_entries)
    if redirect_target is not None:
        return redirect_target
    if resolved.exists():
        return resolved
    return None


def _resolve_doc_redirect_path(
    repo_root: Path,
    candidate: Path,
    redirect_entries: Sequence[Dict[str, str]],
) -> Optional[Path]:
    """Resolve one docs/ path through control-plane redirect rules."""
    if not redirect_entries:
        return None
    try:
        rel = candidate.relative_to(repo_root)
    except ValueError:
        return None
    rel_path = rel.as_posix()
    if not rel_path.startswith('docs/'):
        return None
    doc_rel = rel_path[len('docs/') :]
    redirected = resolve_redirect_target(doc_rel, redirect_entries)
    if redirected == doc_rel or not redirected.endswith('.md'):
        return None
    redirected_path = (repo_root / 'docs' / redirected).resolve()
    if redirected_path.exists():
        return redirected_path
    return None


def _iter_trimmed_parent_paths(file_part: str) -> Iterable[str]:
    """Yield progressively less parent-heavy variants of one relative path."""
    trimmed = file_part
    while trimmed.startswith('../'):
        trimmed = trimmed[3:]
        if trimmed:
            yield trimmed


def _candidate_bases(current_file: Path, legacy_origin: Optional[Path]) -> Iterable[Path]:
    """Yield rewrite contexts in priority order."""
    yielded = set()
    for path in (legacy_origin, current_file):
        if path is None:
            continue
        resolved = path.resolve()
        if resolved in yielded:
            continue
        yielded.add(resolved)
        yield resolved


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the CLI."""
    del argv
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
