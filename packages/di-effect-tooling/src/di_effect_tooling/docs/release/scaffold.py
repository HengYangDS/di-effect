"""Lower-level scaffolding for one versioned release notes document from the central changelog.

Responsibility: Create ``release-notes-v<semver>.md`` seeded from the matching changelog release
section and optionally refresh DocOS artifacts as a lower-level release helper.
Usage: Prefer the registered release-prepare command for the default release flow;
run this scaffold directly only when you need to reseed the draft release notes document.
Boundary: Reads local repo docs and package READMEs; writes local repo docs and generated artifacts
only; no network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from datetime import UTC
from datetime import date
from datetime import datetime
from pathlib import Path
from typing import Protocol
from typing import cast

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.options import true_option
from di_effect_tooling.cli.runtime.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.docs.artifacts.catalog import generate_catalog
from di_effect_tooling.docs.docos.registry.materialize import materialize_registry
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.package.metadata.deployment.release_docs.changelog import (
    extract_changelog_release_section,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.config import (
    RELEASE_HUB_CURRENT_EXAMPLE_RE,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.package_impact.summary import (
    collect_package_impact_links,
)
from di_effect_tooling.repo.package.metadata.deployment.release_docs.package_impact.summary import (
    package_name_from_readme_target,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

_RELEASE_PREPARE_COMMAND = build_command_plane_tool_text('docs.release.prepare', '<semver>')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help=(
        'Lower-level release-notes scaffolding primitive seeded from the central changelog. '
        f'Prefer `{_RELEASE_PREPARE_COMMAND}` for the default release flow.'
    ),
    add_completion=False,
)

VERSION_ARGUMENT = typer.Argument(..., help='Semantic version, for example 0.3.1 or v0.3.1.')


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    version: str = VERSION_ARGUMENT,
    release_date: str | None = typer.Option(
        None, '--release-date', help='Release date in YYYY-MM-DD format. Defaults to today.'
    ),
    last_updated: str | None = typer.Option(
        None, '--last-updated', help='Last updated date in YYYY-MM-DD format. Defaults to today.'
    ),
    status: str = typer.Option('Draft', '--status', help='Release notes status label.'),
    merge_commit: str = typer.Option(
        'TBD', '--merge-commit', help='Merge commit SHA or placeholder.'
    ),
    *,
    dry_run: bool = dry_run_option(help_text='Preview output without writing files.'),
    force: bool = false_option('--force', help='Overwrite an existing release notes file.'),
    refresh_docos: bool = true_option(
        '--refresh-docos/--no-refresh-docos',
        help='Refresh registry, catalog, and docs toctree after writing the file.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the lower-level release-notes scaffold command; prefer `prepare` for normal release flow."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _ReleaseScaffoldArgs(Protocol):
    version: str
    release_date: str | None
    last_updated: str | None
    force: bool
    status: str
    merge_commit: str
    dry_run: bool
    refresh_docos: bool


def _run(args: object) -> int:
    root = repo_root()
    prepared_args = cast('_ReleaseScaffoldArgs', args)
    try:
        version = _normalize_version(prepared_args.version)
        release_date = _normalize_date(prepared_args.release_date)
        last_updated = _normalize_date(prepared_args.last_updated)
        package_links = _resolve_release_package_links(root, version)
        readme_path, readme_content = _render_updated_release_hub_readme(
            root,
            version=version,
            last_updated=last_updated,
        )
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2

    rel_path = RELEASE_DOCS_ROOT / RELEASE_NOTES_FILENAME.format(version=version)
    target_path = root / rel_path
    if target_path.exists() and not bool(prepared_args.force):
        emit_line(f'File already exists: {rel_path.as_posix()}', file=sys.stderr)
        return 1

    content = _render_release_notes(
        version=version,
        release_date=release_date,
        last_updated=last_updated,
        status=str(prepared_args.status),
        merge_commit=str(prepared_args.merge_commit),
        package_links=package_links,
    )
    if bool(prepared_args.dry_run):
        emit_line(f'DRY RUN: {rel_path.as_posix()}')
        emit_line(content)
        emit_line(
            f'Would update: {readme_path.relative_to(root).as_posix()} -> release-notes-v{version}.md'
        )
        return 0

    write_text_path(target_path, content, encoding='utf-8', newline='\n')
    emit_line(f'Created: {rel_path.as_posix()}')
    write_text_path(readme_path, readme_content, encoding='utf-8', newline='\n')
    emit_line(f'Updated: {readme_path.relative_to(root).as_posix()}')
    if not bool(prepared_args.refresh_docos):
        return 0

    try:
        _refresh_docos_outputs(root, rel_path=rel_path)
    except (OSError, RuntimeError, ValueError) as exc:
        emit_line('DocOS refresh failed after writing release notes.', file=sys.stderr)
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line('DocOS outputs refreshed.')
    return 0


def _normalize_version(raw: str) -> str:
    match = SEMVER_RE.fullmatch(str(raw).strip())
    if match is None:
        raise ValueError('version must be semantic version X.Y.Z or vX.Y.Z')
    return match.group(1)


def _normalize_date(raw: str | None) -> str:
    if raw in (None, ''):
        return _today()
    try:
        return date.fromisoformat(str(raw)).isoformat()
    except ValueError as exc:
        message = f'date must use YYYY-MM-DD format: {raw}'
        raise ValueError(message) from exc


def _today() -> str:
    return datetime.now(tz=UTC).astimezone().date().isoformat()


def _resolve_release_package_links(root: Path, version: str) -> tuple[str, ...]:
    changelog_path = root / CHANGELOG_REL_PATH
    if not changelog_path.is_file():
        message = f'missing changelog: {CHANGELOG_REL_PATH.as_posix()}'
        raise ValueError(message)
    changelog_text = read_text(changelog_path, encoding='utf-8')
    release_section = extract_changelog_release_section(changelog_text, version)
    if release_section is None:
        message = f'changelog release section is missing for version {version}: {CHANGELOG_REL_PATH.as_posix()}'
        raise ValueError(message)
    package_links = collect_package_impact_links(release_section)
    if not package_links:
        message = (
            f'changelog release section [{version}] must include package README links in Package impact '
            'summary'
        )
        raise ValueError(message)
    return package_links


def _render_updated_release_hub_readme(
    root: Path,
    *,
    version: str,
    last_updated: str,
) -> tuple[Path, str]:
    readme_path = root / RELEASE_HUB_README_REL_PATH
    if not readme_path.is_file():
        message = f'missing release hub README: {RELEASE_HUB_README_REL_PATH.as_posix()}'
        raise ValueError(message)
    current = read_text(readme_path, encoding='utf-8')
    replacement = f'[release-notes-v{version}.md](release-notes-v{version}.md)'
    updated, count = RELEASE_HUB_CURRENT_EXAMPLE_RE.subn(replacement, current, count=1)
    if count == 0:
        message = f'release hub README current example link missing or malformed: {RELEASE_HUB_README_REL_PATH.as_posix()}'
        raise ValueError(message)
    updated = LAST_UPDATED_LINE_RE.sub(f'- **Last Updated**: {last_updated}', updated, count=1)
    return readme_path, updated


def _render_package_rows(package_links: tuple[str, ...]) -> str:
    rows = []
    for target in package_links:
        package_name = package_name_from_readme_target(target)
        rows.append(f'| [`{package_name}`]({_release_notes_readme_target(target)}) | TBD | TBD |')
    return '\n'.join(rows)


def _release_notes_readme_target(target: str) -> str:
    if target.startswith('../../../packages/'):
        return target
    if target.startswith('packages/'):
        return f'../../../{target}'
    return target


def _render_release_notes(
    *,
    version: str,
    release_date: str,
    last_updated: str,
    status: str,
    merge_commit: str,
    package_links: tuple[str, ...],
) -> str:
    return RELEASE_NOTES_TEMPLATE.format(
        version=version,
        release_date=release_date,
        last_updated=last_updated,
        status=status,
        merge_commit=merge_commit,
        package_impact_heading=PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING,
        package_rows=_render_package_rows(package_links),
    )


def _refresh_docos_outputs(root: Path, *, rel_path: Path) -> None:
    materialize_registry(
        root,
        source='filesystem',
        prune=True,
        paths=[rel_path],
    )
    generate_catalog(root)
    _generate_docs_toctree(root)


def _generate_docs_toctree(root: Path) -> None:
    docs_root = root / 'docs'
    output_path = docs_root / '_generated' / 'all_docs.rst'
    docnames: list[str] = []
    for path in resolve_doc_paths(
        docs_root,
        repo_root=root,
        extensions=('.md', '.rst'),
        skip_parts=set(DEFAULT_SKIP_PARTS.union(DOCS_TOCTREE_EXCLUDE_DIRS)),
    ):
        rel = path.relative_to(docs_root)
        if rel in DOCS_TOCTREE_EXCLUDE_FILES:
            continue
        docnames.append(rel.with_suffix('').as_posix())
    content = _render_toctree(sorted(set(docnames)))
    write_text_path(output_path, content, encoding='utf-8', newline='\n')


def _render_toctree(docnames: list[str]) -> str:
    lines = [
        'All Docs',
        '========',
        '',
        '.. toctree::',
        '   :maxdepth: 1',
        '',
    ]
    lines.extend(f'   ../{name}' for name in docnames)
    lines.append('')
    return '\n'.join(lines)


# ============================================================================
# Module State
# ============================================================================

RELEASE_DOCS_ROOT = Path('docs') / 'operations' / 'release'
CHANGELOG_REL_PATH = Path(PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH)
RELEASE_HUB_README_REL_PATH = RELEASE_DOCS_ROOT / 'README.md'
RELEASE_NOTES_FILENAME = 'release-notes-v{version}.md'
SEMVER_RE = re.compile(r'^v?(\d+\.\d+\.\d+)$')
LAST_UPDATED_LINE_RE = re.compile(r'^- \*\*Last Updated\*\*: .+$', re.MULTILINE)
DOCS_TOCTREE_EXCLUDE_DIRS = {'_build', '_static', '_templates', '_generated'}
DOCS_TOCTREE_EXCLUDE_FILES = {
    Path('index.rst'),
    Path('studies/creative_mode_template.md'),
}
RELEASE_NOTES_TEMPLATE = """# Release Notes - di-effect v{version}

- **Status**: {status}
- **Last Updated**: {last_updated}

- **Release Date**: {release_date}
- **Git Tag**: v{version}
- **Merge Commit**: {merge_commit}

## Overview

TBD.

## {package_impact_heading}

Package READMEs link back to the central release hub, so this table is the fast path when you need
package-scoped context without scattering release history back into package roots. Row order is
seeded from [CHANGELOG.md](../../../CHANGELOG.md); fill `Impact` and `Scan first` before
publishing.

| Package | Impact | Scan first |
| --- | --- | --- |
{package_rows}

---

## Highlights

### Architecture

- TBD.

### Quality

- TBD.

### Performance

- TBD.

### Documentation

- TBD.

## Installation

### Release Artifacts

```bash
python -m pip install var/artifacts/packages/di-effect-core/di_effect_core-{version}-py3-none-any.whl
```

### Package Index

```bash
python -m pip install --index-url <your-package-index-url> "di-effect-core[all]=={version}"
```

Repo-local editable installs remain valid for local development, but they are not the release or
deployment surface.

## Migration

- TBD.

## Documentation

- [CHANGELOG.md](../../../CHANGELOG.md)
- [Release Hub](README.md)
"""

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
