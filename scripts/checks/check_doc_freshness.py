"""Check documentation freshness based on governance policy."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import json
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_freshness_policy import DOC_FRESHNESS_DATE_PREFIX_LEN
from di_effect_tooling.repo.doc_freshness_policy import DOC_FRESHNESS_DEFAULT_CHANGED_ONLY
from di_effect_tooling.repo.doc_freshness_policy import DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_GOVERNANCE = Path(DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG)
DATE_PREFIX_LEN = DOC_FRESHNESS_DATE_PREFIX_LEN

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check documentation freshness.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Docs to check (defaults to signal-driven selection).',
)


@app.command()
def run(
    ctx: typer.Context,
    governance_config: str = typer.Option(
        str(DEFAULT_GOVERNANCE),
        '--governance-config',
        help='Governance config path.',
    ),
    changed_only: bool = typer.Option(
        DOC_FRESHNESS_DEFAULT_CHANGED_ONLY,
        '--changed-only/--all',
        help='Check changed/signal-driven docs only or all governed docs.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref for changed-only diff.',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref for changed-only diff.',
    ),
    propose_archive: bool = typer.Option(
        False,
        '--propose-archive',
        help='Write stale docs to var/reports/docs/archive-candidates.json.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the documentation freshness check."""
    args = SimpleNamespace(
        governance_config=governance_config,
        changed_only=changed_only,
        base=base,
        head=head,
        propose_archive=propose_archive,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    config_path = normalize_path(Path(args.governance_config), root)
    if not config_path.exists():
        emit_check_error(
            'Document freshness',
            reason='governance config not found: {0}'.format(config_path),
        )
        return 2
    policy = _load_policy(config_path)
    classes = _load_doc_classes(policy)
    if not classes:
        emit_check_skip('Document freshness', reason='no doc classes configured')
        return 0

    docs_to_check = _resolve_docs_to_check(
        root=root,
        policy=policy,
        classes=classes,
        changed_only=args.changed_only,
        base=args.base,
        head=args.head,
        paths=args.paths,
    )
    if not docs_to_check:
        emit_check_skip('Document freshness', reason='no documents selected for freshness check')
        return 0

    failures, stale_details = _check_docs(docs_to_check, classes)
    if args.propose_archive and stale_details:
        _write_archive_proposal(root, stale_details)
    if failures:
        emit_check_failure_report(
            'Document freshness',
            issues=failures,
            hint='update freshness metadata or archive stale docs according to the governance policy',
        )
        return 1
    emit_check_success('Document freshness')
    return 0


# ============================================================================
# Helpers
# ============================================================================


@frozen
class _DocClass:
    """Describe a governed documentation class."""

    name: str
    patterns: Tuple[str, ...]
    max_age_days: int
    metadata_field: str
    metadata_required: bool


def _load_policy(path: Path) -> dict:
    """Load the governance policy TOML."""
    payload = read_text(path, encoding='utf-8')
    return tomllib.loads(payload)


def _load_doc_classes(policy: dict) -> List[_DocClass]:
    """Build doc class definitions from policy."""
    classes = []
    raw = policy.get('doc_classes', {})
    if not isinstance(raw, dict):
        return classes
    for name, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        patterns = tuple(str(p) for p in entry.get('patterns', []) if p)
        if not patterns:
            continue
        max_age = int(entry.get('max_age_days', 0) or 0)
        field = str(entry.get('metadata_field', 'Last Updated'))
        required = bool(entry.get('metadata_required', True))
        classes.append(
            _DocClass(
                name=str(name),
                patterns=patterns,
                max_age_days=max_age,
                metadata_field=field,
                metadata_required=required,
            )
        )
    return classes


def _resolve_docs_to_check(
    *,
    root: Path,
    policy: dict,
    classes: Sequence[_DocClass],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    paths: Sequence[Path],
) -> List[Path]:
    """Resolve which documents should be checked."""
    if paths:
        return resolve_doc_paths(root, paths=paths, repo_root=root)

    if not changed_only:
        return _collect_class_docs(root, classes)

    changed = _resolve_changed_files(root, base=base, head=head)
    if changed is None:
        emit_check_notice(
            'Document freshness',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return _collect_class_docs(root, classes)

    docs = set(_select_changed_docs(root, changed))
    if _signals_active(policy, changed):
        docs.update(_expand_high_impact(root, policy))
    return sorted(docs)


def _resolve_changed_files(
    root: Path, *, base: Optional[str], head: Optional[str]
) -> Optional[List[str]]:
    """Resolve changed files using the configured git diff base."""
    base_ref = resolve_diff_base(root, base)
    return git_changed_files(root, base_ref, head)


def _select_changed_docs(root: Path, changed: Sequence[str]) -> Iterable[Path]:
    """Yield changed markdown files that still exist on disk."""
    for entry in changed:
        if not entry.endswith('.md'):
            continue
        path = (root / entry).resolve()
        if path.exists():
            yield path


def _signals_active(policy: dict, changed: Sequence[str]) -> bool:
    """Return True when any freshness signal is triggered."""
    signals = policy.get('signals', {})
    if not isinstance(signals, dict):
        return False
    changed_set = [path.replace('\\', '/') for path in changed]
    for entry in signals.values():
        if not isinstance(entry, dict):
            continue
        paths = entry.get('paths', [])
        if not isinstance(paths, list):
            continue
        for prefix in paths:
            if not prefix:
                continue
            norm = str(prefix).rstrip('/')
            for changed_path in changed_set:
                if changed_path.startswith(norm):
                    return True
    return False


def _expand_high_impact(root: Path, policy: dict) -> Set[Path]:
    """Expand high-impact document patterns from policy."""
    patterns = policy.get('paths', {}).get('high_impact', [])
    return set(_expand_patterns(root, patterns))


def _collect_class_docs(root: Path, classes: Sequence[_DocClass]) -> List[Path]:
    """Collect docs covered by class patterns."""
    patterns: List[str] = []
    for doc_class in classes:
        patterns.extend(doc_class.patterns)
    return list(_expand_patterns(root, patterns))


def _expand_patterns(root: Path, patterns: Sequence[str]) -> Iterable[Path]:
    """Expand glob patterns into unique markdown paths."""
    seen: Set[Path] = set()
    for pattern in patterns:
        if not pattern:
            continue
        glob_pattern = pattern + '**/*.md' if pattern.endswith('/') else pattern
        for path in root.glob(glob_pattern):
            if path.is_dir():
                continue
            if path.suffix != '.md' and path.name != 'README.md':
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield resolved


def _match_doc_class(path: Path, classes: Sequence[_DocClass], root: Path) -> Optional[_DocClass]:
    """Return the doc class for a path if any."""
    posix_path = path.relative_to(root).as_posix()
    for doc_class in classes:
        for pattern in doc_class.patterns:
            if fnmatch.fnmatch(posix_path, pattern):
                return doc_class
    return None


def _check_docs(
    paths: Sequence[Path], classes: Sequence[_DocClass]
) -> Tuple[List[str], List[Dict[str, object]]]:
    """Check document freshness against the configured classes.

    Returns (failures, stale_details) where stale_details contains structured info about each stale
    doc for archive proposals.
    """
    root = repo_root()
    failures: List[str] = []
    stale_details: List[Dict[str, object]] = []
    today = datetime.now(tz=timezone.utc).date()
    for path in paths:
        doc_class = _match_doc_class(path, classes, root)
        if doc_class is None:
            continue
        metadata = _read_metadata(path, doc_class.metadata_field)
        if metadata is None:
            if doc_class.metadata_required:
                rel_path = path.relative_to(root).as_posix()
                failures.append('{0}: missing {1}'.format(rel_path, doc_class.metadata_field))
            continue
        delta = (today - metadata).days
        if doc_class.max_age_days and delta > doc_class.max_age_days:
            rel = path.relative_to(root).as_posix()
            failures.append(
                '{0}: {1} is {2} days old (max {3})'.format(
                    rel,
                    doc_class.metadata_field,
                    delta,
                    doc_class.max_age_days,
                )
            )
            stale_details.append(
                {
                    'path': rel,
                    'class': doc_class.name,
                    'last_updated': metadata.isoformat(),
                    'age_days': delta,
                    'max_age_days': doc_class.max_age_days,
                }
            )
    return failures, stale_details


def _read_metadata(path: Path, field: str) -> Optional[date]:
    """Read a date metadata field from a markdown file."""
    marker = '- **{0}**:'.format(field)
    content = read_text(path, encoding='utf-8')
    for line in content.splitlines():
        if not line.startswith(marker):
            continue
        value = line.split(marker, 1)[1].strip()
        if not value:
            return None
        return _parse_date(value)
    return None


def _parse_date(value: str) -> Optional[date]:
    """Parse a date token from a metadata value."""
    token = value.strip()
    if len(token) >= DATE_PREFIX_LEN:
        token = token[:DATE_PREFIX_LEN]
    try:
        return date_fromisoformat(token)
    except ValueError:
        return None


def _write_archive_proposal(root: Path, stale: List[Dict[str, object]]) -> None:
    """Write stale documents to an archive-candidates report."""
    out_dir = root / 'var' / 'reports' / 'docs'
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / 'archive-candidates.json'
    payload = {
        'generated': datetime.now(tz=timezone.utc).isoformat(),
        'description': 'Documents exceeding freshness threshold — candidates for archival.',
        'candidates': stale,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')
    emit_check_notice(
        'Document freshness',
        notice='archive proposal written: {0} ({1})'.format(
            out_path.relative_to(root).as_posix(),
            _render_candidate_count(len(stale)),
        ),
    )


def _render_candidate_count(count: int) -> str:
    """Render one human-facing candidate count label."""
    if count == 1:
        return '1 candidate'
    return '{0} candidates'.format(count)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
