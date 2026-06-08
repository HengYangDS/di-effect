"""Normalize repository documentation links to the current semantic file layout.

Responsibility: Rewrite repo-local historical markdown links after structure
consolidation, semantic renames, and study tree flattening.
Usage: Run as ``di-effect docs normalize semantic-links``.
Boundary: Repository-local markdown rewrites only; no network or subprocess usage.
"""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from collections.abc import Iterable
from re import Match
from collections.abc import Sequence
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.control_plane import load_redirect_entries
from di_effect_tooling.docs.docos.control_plane import resolve_redirect_target
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from attrs import frozen
from di_effect_tooling.cli.runtime.contracts.surface import check_option

# ============================================================================
# Bootstrap
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Types and Constants
# ============================================================================

PATH_TOKEN_RE = re.compile(r'(?P<path>(?:\.\./|\./)?[A-Za-z0-9_./-]+\.md(?:#[A-Za-z0-9._-]+)?)')
DEFAULT_PATHS = (
    Path('docs'),
    Path('examples'),
    Path('README.md'),
)
DOC_REDIRECTS_PATH = Path('docs/_meta/redirects.toml')
EXPLICIT_REPO_MAPPINGS: tuple[tuple[str, str], ...] = (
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
        'docs/planning/archive/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
    ),
    (
        'docs/planning/ecosystem/01-ecosystem-plan.md',
        'docs/planning/archive/ecosystem/eco-001-ecosystem-plan.md',
    ),
    (
        'docs/planning/ecosystem/02-ssot-alignment-checklist.md',
        'docs/planning/archive/ecosystem/eco-002-ssot-alignment-checklist.md',
    ),
    (
        'docs/planning/ecosystem/03-closed-loop-checklist.md',
        'docs/planning/archive/ecosystem/eco-003-closed-loop-checklist.md',
    ),
    (
        'docs/planning/ecosystem/04-full-picture-progress.md',
        'docs/planning/archive/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize repo-local documentation links to the current semantic file layout.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to docs/examples/root readme).',
)


@app.command()
def run(
    ctx: typer.Context,
    *,
    check: bool = check_option(help_text='Check only; do not modify files.'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: list[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize repository documentation links in markdown files."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _HistoricalBucket:
    old_dir: str
    prefix: str
    readme_actual: str


@frozen
class _HistoricalTree:
    actual_root: str
    buckets: tuple[_HistoricalBucket, ...]
    root_aliases: tuple[tuple[str, str], ...] = ()


def _run(args: DynamicValue) -> int:
    markdown_files = _iter_markdown_files(args.paths)
    changed = _normalize_semantic_links(ROOT, markdown_files, check=args.check)
    if args.check:
        if changed:
            emit_line('Noncanonical documentation links need normalization:')
            for path in changed:
                emit_line(f'- {path.relative_to(ROOT).as_posix()}')
            return 1
        emit_line('Documentation links already normalized.')
        return 0
    for path in changed:
        emit_line(f'Normalized {path.relative_to(ROOT).as_posix()}')
    return 0


def _build_semantic_link_mappings(root: Path) -> tuple[dict[Path, Path], dict[Path, Path]]:
    historical_to_actual: dict[Path, Path] = {}
    actual_to_historical: dict[Path, Path] = {}
    for old_rel, actual_rel in EXPLICIT_REPO_MAPPINGS:
        old_path = (root / old_rel).resolve()
        actual_path = (root / actual_rel).resolve()
        if actual_path.exists():
            historical_to_actual[old_path] = actual_path
            actual_to_historical[actual_path] = old_path
    _register_exact_doc_redirects(root, historical_to_actual, actual_to_historical)
    for tree in HISTORICAL_TREES:
        _register_tree(root, tree, historical_to_actual, actual_to_historical)
    return historical_to_actual, actual_to_historical


def _normalize_semantic_links(
    root: Path,
    markdown_files: Sequence[Path],
    *,
    check: bool = False,
) -> list[Path]:
    historical_to_actual, actual_to_historical = _build_semantic_link_mappings(root)
    redirect_entries = load_redirect_entries(root / DOC_REDIRECTS_PATH)
    changed: list[Path] = []
    for path in markdown_files:
        file_path = path.resolve()
        original = read_text(file_path, encoding='utf-8')
        updated = _rewrite_semantic_links(
            original,
            current_file=file_path,
            historical_to_actual=historical_to_actual,
            actual_to_historical=actual_to_historical,
            redirect_entries=redirect_entries,
            repo_root=root.resolve(),
        )
        if updated == original:
            continue
        changed.append(file_path)
        if not check:
            write_text_path(file_path, updated, encoding='utf-8', newline='\n')
    return changed


def _rewrite_semantic_links(
    text: str,
    *,
    current_file: Path,
    historical_to_actual: dict[Path, Path],
    actual_to_historical: dict[Path, Path],
    redirect_entries: Sequence[dict[str, str]] = (),
    repo_root: Path | None = None,
) -> str:
    current_file = current_file.resolve()
    repo_root = (repo_root or ROOT).resolve()
    historical_origin = actual_to_historical.get(current_file)

    def _replace(match: Match[str]) -> str:
        token = match.group('path')
        if token.startswith('//'):
            return token
        file_part, anchor = _split_anchor(token)
        resolved = _resolve_target(
            file_part=file_part,
            current_file=current_file,
            historical_origin=historical_origin,
            historical_to_actual=historical_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if resolved is None:
            return token
        rewritten = resolved + anchor
        return token if rewritten == token else rewritten

    return PATH_TOKEN_RE.sub(_replace, text)


def _iter_markdown_files(paths: Sequence[Path]) -> list[Path]:
    targets = list(paths or DEFAULT_PATHS)
    return resolve_doc_paths(ROOT, paths=targets, repo_root=ROOT, extensions=('.md',))


def _register_tree(
    root: Path,
    tree: _HistoricalTree,
    historical_to_actual: dict[Path, Path],
    actual_to_historical: dict[Path, Path],
) -> None:
    actual_root = (root / tree.actual_root).resolve()
    for historical_name, actual_name in tree.root_aliases:
        historical_path = (actual_root / historical_name).resolve()
        actual_path = (actual_root / actual_name).resolve()
        if actual_path.exists():
            historical_to_actual[historical_path] = actual_path
            actual_to_historical.setdefault(actual_path, historical_path)
    root_readme = (actual_root / 'README.md').resolve()
    if root_readme.exists():
        actual_to_historical.setdefault(root_readme, root_readme)
    for bucket in tree.buckets:
        _register_bucket(actual_root, bucket, historical_to_actual, actual_to_historical)


def _register_bucket(
    actual_root: Path,
    bucket: _HistoricalBucket,
    historical_to_actual: dict[Path, Path],
    actual_to_historical: dict[Path, Path],
) -> None:
    historical_bucket = (actual_root / bucket.old_dir).resolve()
    actual_readme = (actual_root / bucket.readme_actual).resolve()
    if actual_readme.exists():
        historical_readme = (historical_bucket / 'README.md').resolve()
        historical_to_actual[historical_readme] = actual_readme
        actual_to_historical[actual_readme] = historical_readme
        for historical_name in _extract_local_historical_targets(actual_readme):
            actual_name = _bucket_actual_name(bucket.prefix, historical_name)
            actual_file = (actual_root / actual_name).resolve()
            if not actual_file.exists():
                continue
            historical_file = (historical_bucket / historical_name).resolve()
            historical_to_actual[historical_file] = actual_file
            actual_to_historical.setdefault(actual_file, historical_file)


def _register_exact_doc_redirects(
    root: Path,
    historical_to_actual: dict[Path, Path],
    actual_to_historical: dict[Path, Path],
) -> None:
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
        historical_to_actual[old_path] = actual_path
        actual_to_historical.setdefault(actual_path, old_path)


def _extract_local_historical_targets(path: Path) -> list[str]:
    content = read_text(path, encoding='utf-8')
    targets = {
        _split_anchor(match.group('path'))[0]
        for match in PATH_TOKEN_RE.finditer(content)
        if _is_local_historical_filename(_split_anchor(match.group('path'))[0])
    }
    return sorted(targets)


def _is_local_historical_filename(token: str) -> bool:
    if '/' in token or '\\' in token:
        return False
    if token.startswith(('.', '..')):
        return False
    return token.lower().endswith('.md')


def _bucket_actual_name(prefix: str, historical_name: str) -> str:
    stem = Path(historical_name).stem.replace('_', '-')
    if prefix == 'fit-assessment' and stem == 'compatibility-risks':
        return 'fit-assessment-upgrade-risks.md'
    return f'{prefix}-{stem}.md'


def _split_anchor(token: str) -> tuple[str, str]:
    file_part, separator, anchor = token.partition('#')
    if not separator:
        return token, ''
    return file_part, '#' + anchor


def _resolve_target(
    *,
    file_part: str,
    current_file: Path,
    historical_origin: Path | None,
    historical_to_actual: dict[Path, Path],
    redirect_entries: Sequence[dict[str, str]],
    repo_root: Path,
) -> str | None:
    current_target = _resolve_candidate_target(
        current_file,
        file_part,
        historical_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )
    if current_target is not None:
        current_rel = Path(os.path.relpath(current_target, start=current_file.parent)).as_posix()
        if current_rel == file_part:
            return current_rel
    for base in _candidate_bases(current_file, historical_origin):
        actual_target = _resolve_candidate_target(
            base,
            file_part,
            historical_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if actual_target is None:
            continue
        return Path(os.path.relpath(actual_target, start=current_file.parent)).as_posix()
    legacy_archive_target = _resolve_planning_archive_flat_target(
        file_part=file_part,
        current_file=current_file,
        historical_to_actual=historical_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )
    if legacy_archive_target is not None:
        return Path(os.path.relpath(legacy_archive_target, start=current_file.parent)).as_posix()
    return None


def _resolve_candidate_target(
    base_file: Path,
    file_part: str,
    historical_to_actual: dict[Path, Path],
    *,
    redirect_entries: Sequence[dict[str, str]],
    repo_root: Path,
) -> Path | None:
    candidate = _resolve_candidate_path(
        base_file.parent / file_part,
        historical_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )
    if candidate is not None:
        return candidate
    for trimmed in _iter_trimmed_parent_paths(file_part):
        candidate = _resolve_candidate_path(
            base_file.parent / trimmed,
            historical_to_actual,
            redirect_entries=redirect_entries,
            repo_root=repo_root,
        )
        if candidate is not None:
            return candidate
    return None


def _resolve_candidate_path(
    candidate: Path,
    historical_to_actual: dict[Path, Path],
    *,
    redirect_entries: Sequence[dict[str, str]],
    repo_root: Path,
) -> Path | None:
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    actual_target = historical_to_actual.get(resolved)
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
    redirect_entries: Sequence[dict[str, str]],
) -> Path | None:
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


def _resolve_planning_archive_flat_target(
    *,
    file_part: str,
    current_file: Path,
    historical_to_actual: dict[Path, Path],
    redirect_entries: Sequence[dict[str, str]],
    repo_root: Path,
) -> Path | None:
    if not _is_local_historical_filename(file_part):
        return None
    archive_root = (repo_root / 'docs/planning/archive').resolve()
    try:
        current_file.relative_to(archive_root)
    except ValueError:
        return None
    return _resolve_candidate_path(
        archive_root / file_part,
        historical_to_actual,
        redirect_entries=redirect_entries,
        repo_root=repo_root,
    )


def _iter_trimmed_parent_paths(file_part: str) -> Iterable[str]:
    trimmed = file_part
    while trimmed.startswith('../'):
        trimmed = trimmed[3:]
        if trimmed:
            yield trimmed


def _candidate_bases(current_file: Path, historical_origin: Path | None) -> Iterable[Path]:
    yielded = set()
    for path in (historical_origin, current_file):
        if path is None:
            continue
        resolved = path.resolve()
        if resolved in yielded:
            continue
        yielded.add(resolved)
        yield resolved


# ============================================================================
# Module State
# ============================================================================

VENDOR_TREE = _HistoricalTree(
    actual_root='docs/studies/vendors/dolphindb',
    root_aliases=(('executive_summary.md', 'executive-summary.md'),),
    buckets=(
        _HistoricalBucket('01_fit_assessment', 'fit-assessment', 'fit-assessment-readme.md'),
        _HistoricalBucket('02_poc_planning', 'poc-planning', 'poc-planning-readme.md'),
        _HistoricalBucket('03_integration', 'integration', 'integration-readme-03.md'),
        _HistoricalBucket('04_phase_execution', 'phase-execution', 'phase-execution-readme.md'),
        _HistoricalBucket('05_technical', 'technical', 'technical-readme.md'),
        _HistoricalBucket('06_templates', 'templates', 'templates-readme.md'),
        _HistoricalBucket('07_optimization', 'optimization', 'optimization-readme.md'),
        _HistoricalBucket('08_operations', 'operations', 'operations-readme.md'),
        _HistoricalBucket('09_services', 'services', 'services-readme.md'),
        _HistoricalBucket('10_monitoring', 'monitoring', 'monitoring-readme.md'),
        _HistoricalBucket('11_integration', 'integration', 'integration-readme-11.md'),
        _HistoricalBucket('12_scale', 'scale', 'scale-readme.md'),
        _HistoricalBucket('13_export', 'export', 'export-readme.md'),
        _HistoricalBucket('14_diagnostics', 'diagnostics', 'diagnostics-readme.md'),
        _HistoricalBucket('90_references', 'references', 'references-readme.md'),
    ),
)
GOVERNANCE_TREE = _HistoricalTree(
    actual_root='docs/studies/platform/governance',
    root_aliases=(('executive_summary.md', 'executive-summary.md'),),
    buckets=(
        _HistoricalBucket('01_products', 'products', 'products-readme.md'),
        _HistoricalBucket('02_quality', 'quality', 'quality-readme.md'),
        _HistoricalBucket('03_operations', 'operations', 'operations-readme.md'),
        _HistoricalBucket('04_release', 'release', 'release-readme.md'),
        _HistoricalBucket('05_access', 'access', 'access-readme.md'),
        _HistoricalBucket('06_sla', 'sla', 'sla-readme.md'),
        _HistoricalBucket('07_compliance', 'compliance', 'compliance-readme.md'),
        _HistoricalBucket('08_advanced', 'advanced', 'advanced-readme.md'),
        _HistoricalBucket('09_observability', 'observability', 'observability-readme.md'),
        _HistoricalBucket('10_advanced', 'advanced', 'advanced-readme-alt.md'),
        _HistoricalBucket('11_cost', 'cost', 'cost-readme.md'),
        _HistoricalBucket('12_audit', 'audit', 'audit-readme.md'),
        _HistoricalBucket('13_delivery', 'delivery', 'delivery-readme.md'),
        _HistoricalBucket('90_references', 'references', 'references-readme.md'),
    ),
)
HISTORICAL_TREES = (VENDOR_TREE, GOVERNANCE_TREE)

main = typer_app_main(app)
