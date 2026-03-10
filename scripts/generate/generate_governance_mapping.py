"""Generate policy-to-code governance mapping artifacts."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.config_layout_policy import TOOLING_REPO_DIR
from di_effect_tooling.repo.config_layout_policy import TOOLING_REPO_REQUIRED_FILES
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_MAPPING_OUTPUT_JSON_PATH
from di_effect_tooling.repo.governance_reporting_policy import GOVERNANCE_MAPPING_OUTPUT_MD_PATH
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_SCAN_ROOTS = (
    Path('scripts'),
    Path('packages/di-effect-tooling/src'),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate governance mapping artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    Path(GOVERNANCE_MAPPING_OUTPUT_JSON_PATH),
    '--output',
    help='Output JSON artifact path.',
)
OUTPUT_MD_OPTION = typer.Option(
    Path(GOVERNANCE_MAPPING_OUTPUT_MD_PATH),
    '--output-md',
    help='Output Markdown artifact path.',
)
DOCS_OUTPUT_OPTION = typer.Option(
    Path(GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH),
    '--docs-output',
    help='Generated docs Markdown path.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check that existing mapping artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    docs_output: Path = DOCS_OUTPUT_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate governance mapping JSON/Markdown artifacts."""
    args = SimpleNamespace(
        output=output,
        output_md=output_md,
        docs_output=docs_output,
        check=check,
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


def _scan_python_sources(root: Path) -> Dict[str, str]:
    """Read Python source content for mapping lookup."""
    sources: Dict[str, str] = {}
    for rel_root in _SCAN_ROOTS:
        scan_root = root / rel_root
        if not scan_root.exists():
            continue
        for path in sorted(scan_root.rglob('*.py')):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            sources[rel] = read_text(path, encoding='utf-8', errors='replace')
    return sources


def _expected_paths_for_policy(policy_file: str) -> Tuple[str, ...]:
    """Return expected code/check paths for a policy filename."""
    stem = Path(policy_file).stem
    candidates = [
        'scripts/checks/check_{0}.py'.format(stem),
        'packages/di-effect-tooling/src/di_effect_tooling/repo/{0}_policy.py'.format(stem),
    ]
    if stem == 'format_selection':
        candidates.append('packages/di-effect-tooling/src/di_effect_tooling/format/policy.py')
    if stem == 'format_exceptions':
        candidates.append('packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py')
    if stem in {'section_governance', 'section_governance_exceptions'}:
        candidates.append('scripts/checks/check_section_governance.py')
    return tuple(candidates)


def _collect_references(
    policy_file: str,
    *,
    sources: Dict[str, str],
) -> List[str]:
    """Collect Python files that reference a policy file token."""
    rel_policy = (TOOLING_REPO_DIR / policy_file).as_posix()
    file_token = policy_file
    references: List[str] = []
    for rel_path, content in sources.items():
        if rel_policy in content or file_token in content:
            references.append(rel_path)
    return sorted(references)


def _build_payload(root: Path) -> Dict[str, object]:
    """Build governance mapping payload."""
    sources = _scan_python_sources(root)
    policies: List[Dict[str, object]] = []
    for policy_file, label in TOOLING_REPO_REQUIRED_FILES:
        references = _collect_references(policy_file, sources=sources)
        expected_paths = [
            candidate
            for candidate in _expected_paths_for_policy(policy_file)
            if (root / candidate).exists()
        ]
        missing_expected_refs = [path for path in expected_paths if path not in references]
        has_check = any(path.startswith('scripts/checks/check_') for path in references)
        has_policy_module = any(
            path.startswith('packages/di-effect-tooling/src/di_effect_tooling/repo/')
            and path.endswith('_policy.py')
            for path in references
        ) or any(
            path.startswith('packages/di-effect-tooling/src/di_effect_tooling/format/')
            for path in references
        )
        policies.append(
            {
                'policy_file': policy_file,
                'label': label,
                'references': references,
                'reference_count': len(references),
                'expected_paths': expected_paths,
                'missing_expected_refs': missing_expected_refs,
                'has_check': has_check,
                'has_policy_module': has_policy_module,
                'mapped': len(references) > 0,
            }
        )

    mapped = sum(1 for item in policies if bool(item['mapped']))
    with_check = sum(1 for item in policies if bool(item['has_check']))
    with_policy_module = sum(1 for item in policies if bool(item['has_policy_module']))
    total = len(policies)
    coverage_pct = round((float(mapped) / float(total)) * 100.0, 2) if total else 0.0
    return {
        'generated_at_utc': utc_now(),
        'summary': {
            'total_policies': total,
            'mapped_policies': mapped,
            'policies_with_checks': with_check,
            'policies_with_policy_modules': with_policy_module,
            'mapping_coverage_pct': coverage_pct,
        },
        'policies': policies,
    }


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render mapping payload as Markdown report."""
    summary = payload.get('summary', {})
    policies = payload.get('policies', [])
    lines = [
        '# Governance Mapping',
        '',
        '- Generated at (UTC): {0}'.format(payload.get('generated_at_utc', 'unknown')),
        '- Total policies: {0}'.format(summary.get('total_policies', 0)),
        '- Mapping coverage: {0}%'.format(summary.get('mapping_coverage_pct', 0)),
        '- Policies with checks: {0}'.format(summary.get('policies_with_checks', 0)),
        '- Policies with policy modules: {0}'.format(
            summary.get('policies_with_policy_modules', 0)
        ),
        '',
        '___',
        '',
        '## Policy Matrix',
        '',
        '| Policy | Label | Refs | Check | Module | Status |',
        '| --- | --- | ---: | --- | --- | --- |',
    ]
    for item in policies:
        ref_count = int(item.get('reference_count', 0))
        has_check = bool(item.get('has_check'))
        has_policy_module = bool(item.get('has_policy_module'))
        status = 'ok' if ref_count > 0 and has_check else 'review'
        lines.append(
            '| `{0}` | {1} | {2} | {3} | {4} | {5} |'.format(
                item.get('policy_file', ''),
                item.get('label', ''),
                ref_count,
                'yes' if has_check else 'no',
                'yes' if has_policy_module else 'no',
                status,
            )
        )
    lines.extend(
        [
            '',
            '___',
            '',
            '## Reference Details',
            '',
        ]
    )
    for item in policies:
        lines.append('### `{0}`'.format(item.get('policy_file', '')))
        refs = list(item.get('references', []))
        if refs:
            for rel in refs:
                lines.append('- `{0}`'.format(rel))
        else:
            lines.append('- No references found.')
        missing = list(item.get('missing_expected_refs', []))
        if missing:
            lines.append('- Missing expected refs:')
            for rel in missing:
                lines.append('- `{0}`'.format(rel))
        lines.append('')
    return '\n'.join(lines).strip() + '\n'


def _ensure_parent(path: Path) -> Path:
    """Ensure output parent directory exists and return absolute path."""
    if str(path).startswith('var/'):
        return ensure_output_file(path)
    absolute = path if path.is_absolute() else (repo_root() / path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def _write_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    docs_output: Path,
) -> None:
    """Write mapping artifacts."""
    json_path = _ensure_parent(output_json)
    md_path = _ensure_parent(output_md)
    docs_path = _ensure_parent(docs_output)
    write_text(json_path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    write_text(md_path, markdown, encoding='utf-8')
    write_text(docs_path, markdown, encoding='utf-8')


def _check_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    docs_output: Path,
) -> int:
    """Check mapping artifacts without writing changes."""
    expected_json_payload = dict(payload)
    expected_json_payload.pop('generated_at_utc', None)
    expected_json = json.dumps(expected_json_payload, indent=2, sort_keys=True) + '\n'
    expected_md = _normalize_markdown_for_compare(markdown)
    json_path = output_json if output_json.is_absolute() else (repo_root() / output_json)
    md_path = output_md if output_md.is_absolute() else (repo_root() / output_md)
    docs_path = docs_output if docs_output.is_absolute() else (repo_root() / docs_output)

    mismatches: List[str] = []
    current_json = _normalize_json_for_compare(json_path)
    current_md = _normalize_markdown_for_compare(
        read_text(md_path, encoding='utf-8', errors='replace') if md_path.exists() else ''
    )
    current_docs = _normalize_markdown_for_compare(
        read_text(docs_path, encoding='utf-8', errors='replace') if docs_path.exists() else ''
    )
    if current_json != expected_json:
        mismatches.append(json_path.as_posix())
    if current_md != expected_md:
        mismatches.append(md_path.as_posix())
    if current_docs != expected_md:
        mismatches.append(docs_path.as_posix())
    if mismatches:
        emit_line('Governance mapping artifacts are out of date:')
        for path in mismatches:
            emit_line('- {0}'.format(path))
        return 1
    emit_line('Governance mapping artifacts are up to date.')
    return 0


def _normalize_json_for_compare(path: Path) -> str:
    """Normalize JSON artifact content for stable comparisons."""
    if not path.exists():
        return ''
    try:
        payload = json.loads(read_text(path, encoding='utf-8', errors='replace'))
    except json.JSONDecodeError:
        return ''
    if not isinstance(payload, dict):
        return ''
    payload.pop('generated_at_utc', None)
    return json.dumps(payload, indent=2, sort_keys=True) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown artifact content for stable comparisons."""
    lines: List[str] = []
    for line in content.splitlines():
        if line.startswith('- Generated at (UTC):'):
            continue
        trimmed = line.rstrip()
        if _is_thematic_break_line(trimmed):
            trimmed = '---'
        if '|' in trimmed and trimmed.strip().startswith('|'):
            cells = [cell.strip() for cell in trimmed.strip().strip('|').split('|')]
            normalized_cells = []
            separator_row = True
            for cell in cells:
                normalized = _normalize_table_separator_cell(cell)
                if normalized is None:
                    separator_row = False
                    normalized_cells.append(cell)
                    continue
                normalized_cells.append(normalized)
            if separator_row:
                cells = normalized_cells
            else:
                cells = [cell.strip() for cell in normalized_cells]
            trimmed = '| ' + ' | '.join(cells) + ' |'
        if trimmed == '':
            continue
        lines.append(trimmed)
    return '\n'.join(lines).strip() + '\n'


def _is_thematic_break_line(line: str) -> bool:
    """Return True when a line is a markdown thematic break."""
    stripped = line.strip()
    if len(stripped) < 3:
        return False
    return all(ch in {'-', '_', '*'} for ch in stripped)


def _normalize_table_separator_cell(cell: str) -> Optional[str]:
    """Normalize markdown table separator cell when applicable."""
    raw = cell.strip()
    if not raw:
        return None
    for ch in raw:
        if ch not in {'-', ':'}:
            return None
    if '-' not in raw:
        return None
    left = raw.startswith(':')
    right = raw.endswith(':')
    if left and right:
        return ':---:'
    if right:
        return '---:'
    if left:
        return ':---'
    return '---'


def _format_markdown_output(markdown: str, *, root: Path, output_md: Path) -> str:
    """Format generated markdown with repository mdformat profile."""
    config_dir = resolve_mdformat_config_dir(root)
    path = output_md if output_md.is_absolute() else (root / output_md)
    return format_markdown(path, markdown, config_dir=config_dir)


def _run(args: SimpleNamespace) -> int:
    """Execute governance mapping generation/check workflow."""
    root = repo_root()
    payload = _build_payload(root)
    markdown = _render_markdown(payload)
    markdown = _format_markdown_output(markdown, root=root, output_md=args.output_md)
    if bool(args.check):
        return _check_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=args.output,
            output_md=args.output_md,
            docs_output=args.docs_output,
        )
    _write_artifacts(
        payload=payload,
        markdown=markdown,
        output_json=args.output,
        output_md=args.output_md,
        docs_output=args.docs_output,
    )
    emit_line(
        'Governance mapping generated: json={0} md={1} docs={2}'.format(
            args.output, args.output_md, args.docs_output
        )
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
