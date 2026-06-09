"""Generate DocOS rebalance suggestions for document structure health."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from pathlib import Path
from typing import cast
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.docs.docos.runtime.clock import utc_now_timestamp
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.globs import matches_path_glob
from di_effect_tooling.cli.runtime.contracts.options import false_option

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = 'docs'
DEFAULT_OUTPUT_JSON = 'var/reports/docos/rebalance.json'
DEFAULT_OUTPUT_MD = 'var/reports/docos/rebalance.md'
NUMERIC_STEM_RE = re.compile(r'^\d{2}[_-]')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate DocOS rebalance suggestions.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(None, help='Files or directories to scan.')

EXCLUDE_GLOB_OPTION = typer.Option(
    None,
    '--exclude-glob',
    help='Glob patterns to exclude from analysis.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Scan root.'),
    min_lines: int = typer.Option(40, '--min-lines', help='Merge candidate threshold.'),
    min_chars: int = typer.Option(1200, '--min-chars', help='Merge candidate char threshold.'),
    max_merge_headings: int = typer.Option(
        2,
        '--max-merge-headings',
        help='Merge candidate max heading count.',
    ),
    max_lines: int = typer.Option(500, '--max-lines', help='Split candidate threshold.'),
    max_depth: int = typer.Option(6, '--max-depth', help='Max allowed depth.'),
    max_directory_depth: int = typer.Option(
        3,
        '--max-directory-depth',
        help='Max allowed directory nesting depth.',
    ),
    max_flat_files: int = typer.Option(
        15,
        '--max-flat-files',
        help='Max direct markdown files in one non-sharded directory.',
    ),
    max_flat_subdirs: int = typer.Option(
        1,
        '--max-flat-subdirs',
        help='Max direct child directories below one directory.',
    ),
    output_json: str = typer.Option(DEFAULT_OUTPUT_JSON, '--output-json', help='JSON report path.'),
    output_md: str = typer.Option(DEFAULT_OUTPUT_MD, '--output-md', help='Markdown report path.'),
    exclude_glob: list[str] | None = EXCLUDE_GLOB_OPTION,
    *,
    fail_on_findings: bool = false_option(
        '--fail-on-findings',
        help='Return non-zero when any finding exists.',
    ),
    paths: list[Path] = PATHS_ARGUMENT,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run rebalance analysis."""
    config_section = config_section or 'rebalance'
    overrides: dict[str, object] = {}
    if exclude_glob:
        overrides['exclude_glob'] = exclude_glob
    return run_local_prepared_command(
        locals(),
        overrides=overrides,
        runner=_run,
        runner_kwargs={'config_path': config_path, 'config_section': config_section},
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(
    args: DynamicValue,
    *,
    config_path: str | None,
    config_section: str | None,
) -> int:
    root = repo_root()
    scan_root = resolve_repo_path(root, args.root)
    docs = resolve_doc_paths(scan_root, paths=args.paths or None, repo_root=root)
    rebalance_config = _load_rebalance_config(
        root,
        config_path=config_path,
        config_section=config_section,
    )
    dispositions = _config_dispositions(rebalance_config)
    exclude_glob = args.exclude_glob or _config_string_list(rebalance_config.get('exclude_glob'))

    raw_findings = _collect_findings(
        docs,
        root=scan_root,
        min_lines=args.min_lines,
        min_chars=args.min_chars,
        max_merge_headings=args.max_merge_headings,
        max_lines=args.max_lines,
        max_depth=args.max_depth,
        max_directory_depth=args.max_directory_depth,
        max_flat_files=args.max_flat_files,
        max_flat_subdirs=args.max_flat_subdirs,
        exclude_glob=exclude_glob,
    )
    findings, justified_exceptions = _apply_dispositions(raw_findings, dispositions)
    payload = {
        'generated_at': utc_now_timestamp(),
        'scan_root': scan_root.as_posix(),
        'summary': {
            'total_docs': len(docs),
            'raw_findings': len(raw_findings),
            'findings': len(findings),
            'justified_exceptions': len(justified_exceptions),
            'merge_candidates': sum(1 for item in findings if item['kind'] == 'merge_candidate'),
            'split_candidates': sum(1 for item in findings if item['kind'] == 'split_candidate'),
            'depth_violations': sum(1 for item in findings if item['kind'] == 'depth_violation'),
            'directory_depth_violations': sum(
                1 for item in findings if item['kind'] == 'directory_depth_violation'
            ),
            'flat_directory_violations': sum(
                1 for item in findings if item['kind'] == 'flat_directory_violation'
            ),
            'fanout_violations': sum(1 for item in findings if item['kind'] == 'fanout_violation'),
        },
        'findings': findings,
        'justified_exceptions': justified_exceptions,
    }

    _write_json(resolve_repo_path(root, args.output_json), payload)
    _write_markdown(resolve_repo_path(root, args.output_md), payload)
    emit_line(f'Rebalance report written with {len(findings)} findings.')

    if findings and args.fail_on_findings:
        return 1
    return 0


def _load_rebalance_config(
    root: Path,
    *,
    config_path: object,
    config_section: object,
) -> dict[str, object]:
    if not config_path:
        return {}
    resolved = resolve_repo_path(root, str(config_path))
    if not resolved.is_file():
        return {}
    payload = load_toml_mapping(resolved, encoding='utf-8')
    section_name = str(config_section or 'rebalance')
    section = payload.get(section_name)
    if not isinstance(section, dict):
        return {}
    return cast('dict[str, object]', section)


def _config_dispositions(section: Mapping[str, object]) -> list[dict[str, object]]:
    dispositions = section.get('dispositions', [])
    if not isinstance(dispositions, list):
        return []
    return [cast('dict[str, object]', item) for item in dispositions if isinstance(item, dict)]


def _config_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]


def _apply_dispositions(
    findings: list[dict[str, object]],
    dispositions: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    actionable: list[dict[str, object]] = []
    justified: list[dict[str, object]] = []
    for item in findings:
        disposition = _matching_disposition(item, dispositions)
        if disposition is None:
            actionable.append(item)
            continue
        justified.append(
            {
                **item,
                'disposition': str(disposition.get('disposition') or 'justified_exception'),
                'owner': str(disposition.get('owner') or ''),
                'disposition_reason': str(disposition.get('reason') or ''),
            }
        )
    return actionable, justified


def _matching_disposition(
    finding: Mapping[str, object],
    dispositions: list[dict[str, object]],
) -> Mapping[str, object] | None:
    path = str(finding.get('path') or '')
    kind = str(finding.get('kind') or '')
    for disposition in dispositions:
        if not _disposition_kind_matches(kind, disposition):
            continue
        if _disposition_path_matches(path, disposition):
            return disposition
    return None


def _disposition_kind_matches(kind: str, disposition: Mapping[str, object]) -> bool:
    expected = str(disposition.get('kind') or '*').strip()
    return expected in {'', '*'} or expected == kind


def _disposition_path_matches(path: str, disposition: Mapping[str, object]) -> bool:
    exact = str(disposition.get('path') or '').strip()
    if exact and exact == path:
        return True
    pattern = str(disposition.get('path_glob') or '').strip()
    return bool(pattern and matches_path_glob(path, pattern))


def _collect_findings(  # noqa: PLR0913
    docs: list[Path],
    *,
    root: Path,
    min_lines: int,
    min_chars: int,
    max_merge_headings: int,
    max_lines: int,
    max_depth: int,
    max_directory_depth: int,
    max_flat_files: int,
    max_flat_subdirs: int,
    exclude_glob: list[str],
) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    selected_docs = _filter_excluded_docs(docs, root=root, exclude_glob=exclude_glob)
    profiles = _build_directory_profiles(selected_docs, root=root)
    for path in selected_docs:
        rel = path.relative_to(root).as_posix()
        directory = path.parent.relative_to(root).as_posix()
        content, lines = read_text_lines(path, encoding='utf-8')
        line_count = len(lines)
        char_count = len(content)
        heading_count = sum(1 for line in lines if line.lstrip().startswith('#'))
        depth = len(Path(rel).parts)
        if (
            line_count < min_lines
            and char_count < min_chars
            and heading_count <= max_merge_headings
            and path.name != 'README.md'
            and not _is_sharded_directory(directory, profiles)
            and not _has_parent_aggregate(path, root)
        ):
            findings.append(
                {
                    'kind': 'merge_candidate',
                    'path': rel,
                    'lines': line_count,
                    'chars': char_count,
                    'headings': heading_count,
                    'reason': 'below min_lines threshold',
                }
            )
        if line_count > max_lines:
            findings.append(
                {
                    'kind': 'split_candidate',
                    'path': rel,
                    'lines': line_count,
                    'chars': char_count,
                    'reason': 'above max_lines threshold',
                }
            )
        if depth > max_depth:
            findings.append(
                {
                    'kind': 'depth_violation',
                    'path': rel,
                    'depth': depth,
                    'reason': 'directory depth exceeds limit',
                }
            )
    findings.extend(
        _collect_directory_findings(
            profiles,
            max_directory_depth=max_directory_depth,
            max_flat_files=max_flat_files,
            max_flat_subdirs=max_flat_subdirs,
        )
    )
    return sorted(findings, key=lambda item: (str(item.get('path', '')), str(item.get('kind', ''))))


def _filter_excluded_docs(docs: list[Path], *, root: Path, exclude_glob: list[str]) -> list[Path]:
    selected: list[Path] = []
    for path in docs:
        rel = path.relative_to(root).as_posix()
        if matches_any_path_glob(rel, exclude_glob):
            continue
        selected.append(path)
    return selected


def _collect_directory_findings(
    profiles: dict[str, dict[str, object]],
    *,
    max_directory_depth: int,
    max_flat_files: int,
    max_flat_subdirs: int,
) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for directory, profile in sorted(profiles.items()):
        depth = _directory_depth(directory)
        total = _profile_int(profile, 'total')
        child_dirs = _profile_child_dirs(profile)
        if depth > max_directory_depth:
            findings.append(
                {
                    'kind': 'directory_depth_violation',
                    'path': directory,
                    'depth': depth,
                    'reason': 'directory depth exceeds limit',
                }
            )
        if total > max_flat_files and not _is_sharded_directory(directory, profiles):
            findings.append(
                {
                    'kind': 'flat_directory_violation',
                    'path': directory,
                    'files': total,
                    'reason': 'direct markdown file count exceeds limit',
                }
            )
        if len(child_dirs) > max_flat_subdirs:
            findings.append(
                {
                    'kind': 'fanout_violation',
                    'path': directory,
                    'subdirs': len(child_dirs),
                    'reason': 'direct child directory count exceeds limit',
                }
            )
    return findings


def _build_directory_profiles(docs: list[Path], *, root: Path) -> dict[str, dict[str, object]]:
    profiles: dict[str, dict[str, object]] = {}
    for path in docs:
        directory = path.parent.relative_to(root).as_posix()
        profile = profiles.setdefault(
            directory,
            {'total': 0, 'numeric': 0, 'has_index': 0, 'child_dirs': set()},
        )
        profile['total'] = _profile_int(profile, 'total') + 1
        name = path.name
        if name == 'README.md' or name.endswith('_index.md'):
            profile['has_index'] = 1
        if NUMERIC_STEM_RE.match(path.stem):
            profile['numeric'] = _profile_int(profile, 'numeric') + 1
        _record_child_directories(profiles, path.parent.relative_to(root))
    return profiles


def _record_child_directories(profiles: dict[str, dict[str, object]], directory: Path) -> None:
    parts = directory.parts
    for index in range(len(parts)):
        parent_parts = parts[:index]
        child = parts[index]
        parent = '/'.join(parent_parts) if parent_parts else '.'
        profile = profiles.setdefault(
            parent,
            {'total': 0, 'numeric': 0, 'has_index': 0, 'child_dirs': set()},
        )
        _profile_child_dirs(profile).add(child)


def _profile_child_dirs(profile: dict[str, object]) -> set[str]:
    child_dirs = profile.get('child_dirs')
    if isinstance(child_dirs, set):
        return cast('set[str]', child_dirs)
    typed_child_dirs: set[str] = set()
    profile['child_dirs'] = typed_child_dirs
    return typed_child_dirs


def _profile_int(profile: Mapping[str, object], key: str) -> int:
    value = profile.get(key, 0)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value)
    return 0


def _directory_depth(directory: str) -> int:
    if not directory or directory == '.':
        return 0
    return len(Path(directory).parts)


def _is_sharded_directory(directory: str, profiles: dict[str, dict[str, object]]) -> bool:
    profile = profiles.get(directory)
    if not profile:
        return False
    numeric = _profile_int(profile, 'numeric')
    has_index = bool(profile.get('has_index', 0))
    return numeric >= 8 or (numeric >= 5 and has_index)  # noqa: PLR2004


def _has_parent_aggregate(path: Path, root: Path) -> bool:
    rel = path.relative_to(root)
    if len(rel.parts) < 2:  # noqa: PLR2004
        return False
    directory = rel.parent
    aggregate = directory.parent / f'{directory.name}.md'
    return (root / aggregate).exists()


def _write_json(path: Path, payload: dict) -> None:
    write_json_mapping_path(
        path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )


def _write_markdown(path: Path, payload: dict) -> None:
    summary = payload['summary']
    lines = [
        '# DocOS Rebalance Report',
        '',
        '- Generated At: {}'.format(payload['generated_at']),
        '- Scan Root: {}'.format(payload['scan_root']),
        '- Total Docs: {}'.format(summary['total_docs']),
        '- Raw Findings: {}'.format(summary['raw_findings']),
        '- Findings: {}'.format(summary['findings']),
        '- Justified Exceptions: {}'.format(summary['justified_exceptions']),
        '- Merge Candidates: {}'.format(summary['merge_candidates']),
        '- Split Candidates: {}'.format(summary['split_candidates']),
        '- Depth Violations: {}'.format(summary['depth_violations']),
        '- Directory Depth Violations: {}'.format(summary['directory_depth_violations']),
        '- Flat Directory Violations: {}'.format(summary['flat_directory_violations']),
        '- Fanout Violations: {}'.format(summary['fanout_violations']),
        '',
        '## Findings',
        '',
    ]

    if not payload['findings']:
        lines.extend(['No findings.', ''])
    else:
        for item in payload['findings']:
            reason = item.get('reason', '')
            lines.append(
                '- `{}` {}: {}'.format(item.get('kind', 'finding'), item.get('path', ''), reason)
            )
        lines.append('')

    lines.extend(['## Justified Exceptions', ''])
    justified_exceptions = payload.get('justified_exceptions')
    if not justified_exceptions:
        lines.extend(['No justified exceptions.', ''])
    else:
        for item in justified_exceptions:
            reason = item.get('disposition_reason') or item.get('reason', '')
            lines.append(
                '- `{}` {} -> `{}`: {}'.format(
                    item.get('kind', 'finding'),
                    item.get('path', ''),
                    item.get('disposition', 'justified_exception'),
                    reason,
                )
            )
        lines.append('')

    write_text_path(path, '\n'.join(lines).rstrip() + '\n', encoding='utf-8', newline='\n')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
