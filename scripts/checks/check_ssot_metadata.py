"""Validate SSOT metadata blocks include required fields."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import is_ssot_doc_path
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_ssot_roots
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHECK_TITLE = 'SSOT metadata'
KEY_RE = re.compile(r'^\s*-\s*\*\*([^*]+)\*\*:\s*')
ADR_PREFIXES = (
    'docs/adr/accepted/',
    'docs/adr/archives/',
    'docs/ssot/adr/',
)
WARN_ONLY_NOTICE = 'warn-only enabled; not failing this run'
SINGLE_LINE_BULLET_ERROR = (
    'metadata block must use single-line "- **Key**:" bullets without indented continuation lines'
)
MISSING_HINT = (
    'add one contiguous metadata block immediately after the H1 using single-line '
    '"- **Key**:" bullets for Status, Last Updated (or Date), and Reference map'
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate SSOT metadata blocks.', add_completion=False)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)
_BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Git base ref for changed-scope resolution when no paths are provided.',
)
_HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Git head ref for changed-scope resolution when no paths are provided.',
)
_ALL_OPTION = typer.Option(
    False,
    '--all',
    help='Scan the full governed SSOT documentation surface.',
)
_WARN_ONLY_OPTION = typer.Option(
    False,
    '--warn-only',
    help='Report findings without failing.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = _PATHS_ARG,
    base: Optional[str] = _BASE_OPTION,
    head: Optional[str] = _HEAD_OPTION,
    scan_all: bool = _ALL_OPTION,
    warn_only: bool = _WARN_ONLY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        paths=paths,
        base=base,
        head=head,
        scan_all=scan_all,
        warn_only=warn_only,
    )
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


def _skip_front_matter(lines: List[str]) -> int:
    """Skip front matter."""
    if lines and lines[0].strip() == '---':
        for idx in range(1, len(lines)):
            if lines[idx].strip() == '---':
                return idx + 1
        return len(lines)
    return 0


def _find_h1(lines: List[str], start: int) -> int:
    """Find h1."""
    for idx in range(start, len(lines)):
        if lines[idx].startswith('# '):
            return idx
    return -1


def _collect_metadata(lines: List[str], start: int) -> Tuple[List[str], List[Tuple[int, str]]]:
    """Collect metadata and metadata-shape issues."""
    idx = start
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return [], []
    if not KEY_RE.match(lines[idx]):
        return [], []
    metadata = []
    issues: List[Tuple[int, str]] = []
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            idx += 1
            continue
        if KEY_RE.match(line):
            metadata.append(line.strip())
            idx += 1
            continue
        if line.lstrip().startswith('- '):
            break
        if line[:1].isspace():
            issues.append((idx + 1, SINGLE_LINE_BULLET_ERROR))
        break
    return metadata, issues


def _has_last_updated(fields: Set[str], is_adr: bool) -> bool:
    """Return whether last updated."""
    return bool(
        'last updated' in fields
        or 'last update' in fields
        or 'date' in fields
        or (is_adr and 'updated' in fields)
    )


def _extract_fields(metadata: Sequence[str]) -> Set[str]:
    """Extract normalized field names from metadata bullets."""
    fields: Set[str] = set()
    for line in metadata:
        match = KEY_RE.match(line)
        if match:
            fields.add(match.group(1).strip().lower())
    return fields


def _is_adr_path(rel_path: Path) -> bool:
    """Return whether a repo-relative doc path points to an ADR record."""
    normalized = rel_path.as_posix().lower()
    return rel_path.name.lower().startswith('adr-') and normalized.startswith(ADR_PREFIXES)


def _validate_fields(
    fields: Set[str],
    *,
    rel_path: Path,
    h1_idx: int,
    is_adr: bool,
) -> List[str]:
    """Validate fields."""
    rel_label = rel_path.as_posix()
    issues = []
    if 'reference map' not in fields:
        issues.append(f'{rel_label}:{h1_idx + 1} metadata missing Reference map')
    if 'status' not in fields:
        issues.append(f'{rel_label}:{h1_idx + 1} metadata missing Status')
    if not _has_last_updated(fields, is_adr):
        issues.append(f'{rel_label}:{h1_idx + 1} metadata missing Last Updated/Date')
    return issues


def _scan_ssot_file(path: Path, root: Path) -> List[str]:
    """Return scan ssot file."""
    if not path.is_file():
        return []
    rel_path = path.relative_to(root)
    rel_label = rel_path.as_posix()
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    start = _skip_front_matter(lines)
    h1_idx = _find_h1(lines, start)
    if h1_idx == -1:
        return []
    metadata, metadata_issues = _collect_metadata(lines, h1_idx + 1)
    if not metadata:
        return [f'{rel_label}:{h1_idx + 1} missing metadata block']
    if metadata_issues:
        return [f'{rel_label}:{line_no} {message}' for line_no, message in metadata_issues]
    fields = _extract_fields(metadata)
    return _validate_fields(fields, rel_path=rel_path, h1_idx=h1_idx, is_adr=_is_adr_path(rel_path))


def _resolve_ssot_doc_paths(
    root: Path,
    *,
    ssot_roots: Sequence[Path],
    paths: Optional[Sequence[Path]] = None,
) -> List[Path]:
    """Resolve markdown files under the active SSOT roots."""
    resolved: List[Path] = []
    seen: Set[Path] = set()
    for ssot_root in ssot_roots:
        candidates = resolve_doc_paths(ssot_root, paths=paths, repo_root=root)
        for candidate in sorted(candidates):
            if candidate in seen:
                continue
            seen.add(candidate)
            resolved.append(candidate)
    return resolved


def _resolve_changed_ssot_doc_paths(
    root: Path,
    *,
    ssot_roots: Sequence[Path],
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Resolve changed SSOT markdown files from git diff state."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    targets = [Path(rel_path) for rel_path in changed if is_ssot_doc_path(rel_path)]
    if not targets:
        return []
    return _resolve_ssot_doc_paths(root, ssot_roots=ssot_roots, paths=targets)


def _render_file_count(count: int) -> str:
    """Render one human-facing SSOT file count."""
    if count == 1:
        return '1 SSOT markdown file'
    return '{0} SSOT markdown files'.format(count)


def _findings_report_sections(
    *,
    files_checked: int,
    issues: Sequence[str],
    warn_only: bool,
) -> List[dict]:
    """Build structured report sections for SSOT metadata findings."""
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'warning' if warn_only else 'failed'),
                ('Files checked', files_checked),
                ('Issues', len(issues)),
            ],
        ),
        section_payload('Issues', bullets=list(issues)),
    ]
    if warn_only:
        sections.append(section_payload('Notice', bullets=[WARN_ONLY_NOTICE]))
    else:
        sections.append(section_payload('Hint', bullets=[MISSING_HINT]))
    return sections


def _emit_findings(
    *,
    files_checked: int,
    issues: Sequence[str],
    warn_only: bool,
) -> None:
    """Emit one findings report with warning or failure severity."""
    if not warn_only:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=[('Files checked', files_checked)],
            issues=issues,
            hint=MISSING_HINT,
        )
        return

    sections = _findings_report_sections(
        files_checked=files_checked,
        issues=issues,
        warn_only=True,
    )
    emit_report(
        render_report_payload(CHECK_TITLE, sections),
        level='warning',
        report_type='ssot_metadata',
        report_title=CHECK_TITLE,
        report_sections=sections,
    )


def _resolve_target_files(args, *, root: Path, ssot_roots: Sequence[Path]) -> Optional[List[Path]]:
    """Resolve the active target files for this invocation."""
    raw_paths = list(getattr(args, 'paths', []) or [])
    if raw_paths:
        return _resolve_ssot_doc_paths(root, ssot_roots=ssot_roots, paths=raw_paths)
    if getattr(args, 'scan_all', False):
        return _resolve_ssot_doc_paths(root, ssot_roots=ssot_roots)
    return _resolve_changed_ssot_doc_paths(
        root,
        ssot_roots=ssot_roots,
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
    )


def _run(args) -> int:
    """Run."""
    root = repo_root()
    ssot_roots = resolve_ssot_roots(repo_root=root)
    if not ssot_roots:
        emit_check_skip(CHECK_TITLE, reason='no SSOT markdown files to check')
        return 0

    ssot_files = _resolve_target_files(args, root=root, ssot_roots=ssot_roots)
    if ssot_files is None:
        emit_check_error(
            CHECK_TITLE,
            reason='unable to resolve git changed files; pass explicit SSOT paths or use --all',
        )
        return 2
    if not ssot_files:
        emit_check_skip(CHECK_TITLE, reason='no SSOT markdown files to check')
        return 0

    errors: List[str] = []
    for path in sorted(ssot_files):
        errors.extend(_scan_ssot_file(path, root))

    if errors:
        warn_only = bool(getattr(args, 'warn_only', False))
        _emit_findings(
            files_checked=len(ssot_files),
            issues=errors,
            warn_only=warn_only,
        )
        return 0 if warn_only else 1

    emit_check_success(
        CHECK_TITLE, detail='checked {0}'.format(_render_file_count(len(ssot_files)))
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
