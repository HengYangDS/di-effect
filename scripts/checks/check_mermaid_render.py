"""Validate Mermaid blocks by rendering with mermaid-cli."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.lint.paths import MERMAID_CONFIG
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_MERMAID_DIR
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_ROOT = Path('docs')
DEFAULT_CONFIG = MERMAID_CONFIG
DEFAULT_OUTPUT = Path(DOCS_MERMAID_DIR)
DEFAULT_ARTIFACT_INDEX = '.artifact_index.json'
DEFAULT_ROOT_PUPPETEER_CONFIG = '.puppeteer.root-safe.json'
DEFAULT_MIN_JOBS = 4
DEFAULT_MAX_JOBS = 16
DEFAULT_CI_MAX_JOBS = 8

FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
LEGACY_THEME_NEUTRAL_RE = re.compile(
    r'%%\{init:\s*\{.*?"theme"\s*:\s*"neutral".*?}%%',
    re.IGNORECASE | re.DOTALL,
)
INIT_LINE_RE = re.compile(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$')

EXCLUDE_ROOTS = DEFAULT_SKIP_ROOTS
EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to --root).',
)

app = typer.Typer(help='Render Mermaid blocks to validate syntax.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        str(DEFAULT_ROOT),
        '--root',
        help='Root directory to scan for Markdown files.',
    ),
    mermaid_config: str = typer.Option(
        str(DEFAULT_CONFIG),
        '--mermaid-config',
        help='Mermaid CLI config file path.',
    ),
    output_dir: str = typer.Option(
        str(DEFAULT_OUTPUT),
        '--output-dir',
        help='Output directory for rendered Mermaid diagrams.',
    ),
    jobs: int = typer.Option(
        0,
        '--jobs',
        '-j',
        help='Number of parallel render jobs (0 = auto).',
    ),
    cache: bool = typer.Option(
        True,
        '--cache/--no-cache',
        help='Reuse renders when Mermaid blocks are unchanged.',
    ),
    forbid_legacy_neutral_theme: bool = typer.Option(
        False,
        '--forbid-legacy-neutral-theme/--allow-legacy-neutral-theme',
        help='Fail when Mermaid blocks use legacy inline theme "neutral".',
    ),
    strip_default_renderer: bool = typer.Option(
        False,
        '--strip-default-renderer/--keep-default-renderer',
        help='Strip inline flowchart.defaultRenderer before rendering blocks.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run mermaid rendering for markdown files."""
    args = prepare_cli_args(
        ctx,
        root=root,
        mermaid_config=mermaid_config,
        output_dir=output_dir,
        jobs=jobs,
        cache=cache,
        forbid_legacy_neutral_theme=forbid_legacy_neutral_theme,
        strip_default_renderer=strip_default_renderer,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    repo = repo_root()
    env_jobs = get_env('DI_EFFECT_MERMAID_JOBS', default=None)
    if env_jobs and args.jobs == 0:
        try:
            args.jobs = int(env_jobs)
        except ValueError:
            emit_check_notice(
                'Mermaid render',
                notice='invalid DI_EFFECT_MERMAID_JOBS value "{0}"; using default worker limit'.format(
                    env_jobs
                ),
            )
    env_cache = get_env('DI_EFFECT_MERMAID_CACHE', default=None)
    if env_cache:
        args.cache = get_env_bool('DI_EFFECT_MERMAID_CACHE', default=args.cache)
    root_path = normalize_path(Path(args.root), repo)
    config_path = normalize_path(Path(args.mermaid_config), repo)
    output_dir = normalize_path(Path(args.output_dir), repo)
    return _run(args, repo, root_path, config_path, output_dir)


# ============================================================================
# Helpers
# ============================================================================


def _probe_command(cmd: Sequence[str]) -> bool:
    """Return True when the command can run successfully."""
    try:
        result = run_command(
            [*cmd, '--version'],
            capture_output=True,
        )
    except OSError:
        return False
    return result.returncode == 0


def _wrap_cmd(exe: str) -> Sequence[str]:
    """Wrap Windows batch executables with cmd when needed."""
    if sys.platform.startswith('win') and exe.lower().endswith(('.cmd', '.bat')):
        return ['cmd', '/c', exe]
    return [exe]


def _select_command(repo: Path) -> Sequence[str]:
    """Select the mermaid-cli command to execute."""
    local_bin = repo / 'node_modules' / '.bin'
    local_mmdc = local_bin / 'mmdc'
    local_mmdc_cmd = local_bin / 'mmdc.cmd'
    if local_mmdc_cmd.exists():
        return _wrap_cmd(str(local_mmdc_cmd))
    if local_mmdc.exists():
        return _wrap_cmd(str(local_mmdc))
    cmd = resolve_npx_command(
        '@mermaid-js/mermaid-cli',
        exec_name='mmdc',
        install_hint='Install mmdc or ensure npx can fetch it.',
    )
    if len(cmd) == 1:
        return _wrap_cmd(cmd[0])
    return _wrap_cmd(cmd[0]) + list(cmd[1:])


def _expand_paths(paths: List[Path], repo: Path) -> List[Path]:
    """Expand input paths into markdown files."""
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for path in resolve_doc_paths(
        repo,
        paths=paths,
        repo_root=repo,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    ):
        if path in seen:
            continue
        seen.add(path)
        expanded.append(path)
    return expanded


def _extract_blocks(path: Path) -> List[Tuple[int, str]]:
    """Extract Mermaid code blocks from a markdown file."""
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []
    blocks: List[Tuple[int, str]] = []
    current: List[str] = []
    fence_char = None
    fence_len = 0
    start_line = 0
    in_mermaid = False

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if not in_mermaid:
            match = FENCE_START_RE.match(stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                start_line = line_no + 1
                in_mermaid = True
                current = []
            continue

        end_match = FENCE_END_RE.match(stripped)
        if (
            end_match
            and end_match.group(1)[0] == fence_char
            and len(end_match.group(1)) >= fence_len
        ):
            blocks.append((start_line, '\n'.join(current)))
            in_mermaid = False
            fence_char = None
            fence_len = 0
            start_line = 0
            current = []
            continue

        current.append(line)

    return blocks


def _has_legacy_neutral_theme(block: str) -> bool:
    """Return True when a Mermaid block uses legacy inline neutral theme."""
    return LEGACY_THEME_NEUTRAL_RE.search(block) is not None


def _strip_inline_default_renderer(block: str) -> str:
    """Strip inline flowchart.defaultRenderer from a Mermaid block init line."""
    lines = block.splitlines()
    for idx, line in enumerate(lines):
        if not line.strip():
            continue
        match = INIT_LINE_RE.match(line)
        if not match:
            return block
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            return block
        if not isinstance(payload, dict):
            return block
        flowchart = payload.get('flowchart')
        if not isinstance(flowchart, dict) or 'defaultRenderer' not in flowchart:
            return block
        flowchart.pop('defaultRenderer', None)
        if not flowchart:
            payload.pop('flowchart', None)
        if not payload:
            del lines[idx]
        else:
            lines[idx] = (
                '%%{init: ' + json.dumps(payload, sort_keys=True, ensure_ascii=True) + '}%%'
            )
        return '\n'.join(lines)
    return block


def _artifact_paths(output_dir: Path, rel_path: Path, index: int) -> Tuple[Path, Path, Path]:
    """Return artifact paths for a Mermaid block."""
    digest = hashlib.sha256(f'{rel_path.as_posix()}:{index}'.encode('utf-8')).hexdigest()[:12]
    stem = rel_path.stem.replace(' ', '_')
    base = f'{stem}_{index:02d}_{digest}'
    return output_dir / f'{base}.mmd', output_dir / f'{base}.svg', output_dir / f'{base}.sha256'


def _block_hash(block: str, config_hash: str) -> str:
    """Return a content hash for a Mermaid block and config."""
    digest = hashlib.sha256()
    digest.update(config_hash.encode('utf-8'))
    digest.update(b'\n')
    digest.update(block.encode('utf-8'))
    return digest.hexdigest()


def _read_artifact_index(path: Path) -> Dict[str, str]:
    """Read artifact index mapping SVG names to source markdown paths."""
    if not path.is_file():
        return {}
    try:
        payload = load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}
    result: Dict[str, str] = {}
    for key, value in payload.items():
        if isinstance(key, str) and isinstance(value, str):
            result[key] = value
    return result


def _prune_stale_scope_artifacts(
    *,
    output_dir: Path,
    artifact_index: Dict[str, str],
    scope_sources: Set[str],
    expected_svg_names: Set[str],
) -> int:
    """Prune stale artifact bundles for markdown files in current scope."""
    stale_names = [
        svg_name
        for svg_name, source in artifact_index.items()
        if source in scope_sources and svg_name not in expected_svg_names
    ]
    pruned = 0
    for svg_name in stale_names:
        stem = Path(svg_name).stem
        for ext in ('.mmd', '.svg', '.sha256'):
            try:
                (output_dir / f'{stem}{ext}').unlink()
            except FileNotFoundError:
                pass
            except OSError:
                continue
        artifact_index.pop(svg_name, None)
        pruned += 1
    return pruned


def _read_int_env(name: str, default: int) -> int:
    """Read an integer from environment with fallback."""
    raw = get_env(name, default=None)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        emit_check_notice(
            'Mermaid render',
            notice='invalid {0} value "{1}"; using default {2}'.format(name, raw, default),
        )
        return default


def _resolve_jobs(jobs: int, total_jobs: int) -> int:
    """Resolve the number of render workers."""
    if jobs > 0:
        return max(1, jobs)
    cpu_count = os.cpu_count() or 1
    min_jobs = max(1, _read_int_env('DI_EFFECT_MERMAID_JOBS_MIN', DEFAULT_MIN_JOBS))
    default_max = DEFAULT_CI_MAX_JOBS if get_env_bool('CI', default=False) else DEFAULT_MAX_JOBS
    max_jobs = max(1, _read_int_env('DI_EFFECT_MERMAID_JOBS_MAX', default_max))
    target = min(cpu_count, max_jobs, max(1, total_jobs))
    if total_jobs < min_jobs:
        return max(1, total_jobs)
    return max(min_jobs, target)


def _needs_root_safe_puppeteer_config() -> bool:
    """Return True when Mermaid render should disable Chromium sandbox flags."""
    get_euid = getattr(os, 'geteuid', None)
    if not callable(get_euid):
        return False
    try:
        return get_euid() == 0
    except OSError:
        return False


def _ensure_root_safe_puppeteer_config(output_dir: Path) -> Optional[Path]:
    """Write a root-safe Puppeteer config and return its path when needed."""
    if not _needs_root_safe_puppeteer_config():
        return None
    config_path = output_dir / DEFAULT_ROOT_PUPPETEER_CONFIG
    write_json_mapping(
        config_path,
        {'args': ['--no-sandbox', '--disable-setuid-sandbox']},
        indent=2,
        sort_keys=False,
    )
    return config_path


def _render_block(
    cmd: Sequence[str],
    config_path: Path,
    input_path: Path,
    output_path: Path,
    root: Path,
    puppeteer_config_path: Optional[Path] = None,
) -> int:
    """Render a single Mermaid block via mermaid-cli."""
    render_cmd = [
        *cmd,
        '-i',
        str(input_path),
        '-o',
        str(output_path),
        '--quiet',
        '--configFile',
        str(config_path),
    ]
    if puppeteer_config_path is not None:
        render_cmd.extend(['--puppeteerConfigFile', str(puppeteer_config_path)])
    result = run_command(render_cmd, cwd=root)
    return result.returncode


def _render_failure_report(
    *,
    markdown_files: int,
    files_with_blocks: int,
    total_blocks: int,
    rendered_invocations: int,
    skipped: int,
    deduped: int,
    render_failures: List[str],
    legacy_theme_issues: List[str],
) -> str:
    """Render one structured Mermaid render failure report."""
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Markdown files in scope', markdown_files),
                ('Files with Mermaid blocks', files_with_blocks),
                ('Mermaid blocks', total_blocks),
                ('Render invocations', rendered_invocations),
                ('Render failures', len(render_failures)),
                ('Legacy theme violations', len(legacy_theme_issues)),
                ('Unchanged blocks skipped', skipped),
                ('Duplicate blocks reused', deduped),
            ],
        )
    ]
    if render_failures:
        sections.append(render_section('Render failures', bullets=render_failures))
    if legacy_theme_issues:
        sections.append(
            render_section(
                'Legacy inline theme violations',
                bullets=legacy_theme_issues,
            )
        )
    sections.append(
        render_section(
            'Hint',
            bullets=[
                'install and configure mermaid-cli, then replace inline theme "neutral" with global config or inline theme "base"'
            ],
        )
    )
    return render_report('Mermaid render', sections)


def _render_success_detail(
    *,
    total_blocks: int,
    rendered_invocations: int,
    skipped: int,
    deduped: int,
    pruned: int,
) -> str:
    """Render one compact Mermaid render success detail."""
    detail = '{0} block(s), {1} render invocation(s)'.format(total_blocks, rendered_invocations)
    extras = []
    if skipped:
        extras.append('{0} unchanged skipped'.format(skipped))
    if deduped:
        extras.append('{0} duplicate reused'.format(deduped))
    if pruned:
        extras.append('{0} stale artifact(s) pruned'.format(pruned))
    if extras:
        detail += '; ' + ', '.join(extras)
    return detail


def _run(  # noqa: C901, PLR0912, PLR0915
    args: SimpleNamespace,
    repo: Path,
    root_path: Path,
    config_path: Path,
    output_dir_path: Path,
) -> int:
    """Execute Mermaid rendering flow."""
    if not config_path.exists():
        emit_check_error(
            'Mermaid render',
            reason='config file not found: {0}'.format(format_path(config_path, repo)),
        )
        return 2
    try:
        output_dir_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        emit_check_error(
            'Mermaid render',
            reason='failed to create output directory {0}: {1}'.format(
                format_path(output_dir_path, repo),
                exc,
            ),
        )
        return 2

    normalized_paths = [normalize_path(path, repo) for path in args.paths] if args.paths else []
    if not normalized_paths:
        normalized_paths = [root_path]
    normalized_paths = _expand_paths(normalized_paths, repo)

    if not normalized_paths:
        emit_check_skip('Mermaid render', reason='no Markdown files to scan')
        return 0

    render_failures: List[str] = []
    legacy_theme_issues: List[str] = []
    cache_write_failures = 0
    total_blocks = 0
    files_with_blocks = 0
    skipped = 0
    deduped = 0
    pruned = 0
    render_groups: Dict[str, List[Tuple[Path, int, Path, Path, Path]]] = {}
    ready_outputs: Dict[str, Path] = {}
    artifact_index_path = output_dir_path / DEFAULT_ARTIFACT_INDEX
    artifact_index = _read_artifact_index(artifact_index_path)
    scope_sources: Set[str] = set()
    expected_svg_names: Set[str] = set()

    try:
        config_hash = hashlib.sha256(config_path.read_bytes()).hexdigest()
    except OSError as exc:
        emit_check_error(
            'Mermaid render',
            reason='failed to read config file {0}: {1}'.format(
                format_path(config_path, repo),
                exc,
            ),
        )
        return 2

    for md_path in normalized_paths:
        rel = md_path.relative_to(repo)
        rel_source = rel.as_posix()
        rel_display = rel.as_posix()
        scope_sources.add(rel_source)
        blocks = _extract_blocks(md_path)
        if not blocks:
            continue
        files_with_blocks += 1
        for idx, (start_line, block) in enumerate(blocks, 1):
            total_blocks += 1
            render_block = block
            if args.strip_default_renderer:
                render_block = _strip_inline_default_renderer(render_block)
            if args.forbid_legacy_neutral_theme and _has_legacy_neutral_theme(render_block):
                legacy_theme_issues.append(
                    '{0}:{1} Mermaid uses legacy inline theme "neutral"; '
                    'prefer global config or inline theme "base".'.format(
                        rel_display,
                        start_line,
                    )
                )
            input_path, output_path, hash_path = _artifact_paths(output_dir_path, rel, idx)
            expected_svg_names.add(output_path.name)
            artifact_index[output_path.name] = rel_source
            content_hash = _block_hash(render_block, config_hash)
            if args.cache and output_path.exists() and hash_path.exists():
                try:
                    cached_hash = read_text(hash_path, encoding='utf-8').strip()
                except OSError:
                    cached_hash = ''
                if cached_hash == content_hash:
                    skipped += 1
                    ready_outputs.setdefault(content_hash, output_path)
                    continue
            try:
                write_text(input_path, render_block + '\n', encoding='utf-8', newline='\n')
            except OSError as exc:
                emit_check_error(
                    'Mermaid render',
                    reason='failed to stage Mermaid block {0}:{1}: {2}'.format(
                        rel_display, start_line, exc
                    ),
                )
                return 2
            render_groups.setdefault(content_hash, []).append(
                (rel, idx, input_path, output_path, hash_path),
            )

    if total_blocks == 0:
        pruned = _prune_stale_scope_artifacts(
            output_dir=output_dir_path,
            artifact_index=artifact_index,
            scope_sources=scope_sources,
            expected_svg_names=expected_svg_names,
        )
        try:
            write_json_mapping(artifact_index_path, artifact_index)
        except OSError as exc:
            emit_check_error(
                'Mermaid render',
                reason='failed to write artifact index {0}: {1}'.format(
                    format_path(artifact_index_path, repo),
                    exc,
                ),
            )
            return 2
        if pruned > 0:
            emit_check_skip(
                'Mermaid render',
                reason='no Mermaid blocks found; pruned {0} stale artifact(s)'.format(pruned),
            )
        else:
            emit_check_skip('Mermaid render', reason='no Mermaid blocks found')
        return 0

    render_tasks: List[
        Tuple[str, Tuple[Path, int, Path, Path, Path], List[Tuple[Path, int, Path, Path, Path]]]
    ] = []
    for content_hash, jobs in render_groups.items():
        cached_output = ready_outputs.get(content_hash)
        if cached_output:
            for rel, idx, _input_path, output_path, hash_path in jobs:
                rel_display = rel.as_posix()
                if output_path != cached_output:
                    try:
                        shutil.copyfile(cached_output, output_path)
                    except OSError as exc:
                        render_failures.append(
                            '{0}:{1} render failed ({2})'.format(rel_display, idx, exc)
                        )
                        continue
                try:
                    write_text(hash_path, content_hash + '\n', encoding='utf-8', newline='\n')
                except OSError:
                    cache_write_failures += 1
                deduped += 1
            continue
        primary = jobs[0]
        render_tasks.append((content_hash, primary, jobs[1:]))

    if legacy_theme_issues:
        emit_report(
            _render_failure_report(
                markdown_files=len(normalized_paths),
                files_with_blocks=files_with_blocks,
                total_blocks=total_blocks,
                rendered_invocations=len(render_tasks),
                skipped=skipped,
                deduped=deduped,
                render_failures=[],
                legacy_theme_issues=legacy_theme_issues,
            ),
            level='error',
        )
        if cache_write_failures:
            emit_check_notice(
                'Mermaid render',
                notice='failed to update {0} cache file(s); unchanged blocks may re-render on the next run'.format(
                    cache_write_failures
                ),
            )
        return 1

    if render_tasks:
        try:
            puppeteer_config_path = _ensure_root_safe_puppeteer_config(output_dir_path)
        except OSError as exc:
            emit_check_error(
                'Mermaid render',
                reason='failed to write Puppeteer config under {0}: {1}'.format(
                    format_path(output_dir_path, repo),
                    exc,
                ),
            )
            return 2
        if puppeteer_config_path is not None:
            emit_check_notice(
                'Mermaid render',
                notice='running as root; auto-injecting Puppeteer no-sandbox config',
            )
        cmd = _select_command(repo)
        jobs_count = _resolve_jobs(args.jobs, len(render_tasks))
        with ThreadPoolExecutor(max_workers=jobs_count) as executor:
            future_map = {
                executor.submit(
                    _render_block,
                    cmd,
                    config_path,
                    primary[2],
                    primary[3],
                    repo,
                    puppeteer_config_path,
                ): (
                    content_hash,
                    primary,
                    copies,
                )
                for content_hash, primary, copies in render_tasks
            }
            for future in as_completed(future_map):
                content_hash, primary, copies = future_map[future]
                rel, idx, _input_path, output_path, hash_path = primary
                rel_display = rel.as_posix()
                try:
                    exit_code = future.result()
                except Exception as exc:
                    render_failures.append(
                        '{0}:{1} render failed ({2})'.format(rel_display, idx, exc)
                    )
                    continue
                if exit_code != 0:
                    render_failures.append('{0}:{1} render failed'.format(rel_display, idx))
                    continue
                try:
                    write_text(hash_path, content_hash + '\n', encoding='utf-8', newline='\n')
                except OSError:
                    cache_write_failures += 1
                ready_outputs[content_hash] = output_path
                for copy_rel, copy_idx, _copy_input, copy_output, copy_hash in copies:
                    copy_rel_display = copy_rel.as_posix()
                    if copy_output != output_path:
                        try:
                            shutil.copyfile(output_path, copy_output)
                        except OSError as exc:
                            render_failures.append(
                                '{0}:{1} render failed ({2})'.format(
                                    copy_rel_display,
                                    copy_idx,
                                    exc,
                                )
                            )
                            continue
                    try:
                        write_text(copy_hash, content_hash + '\n', encoding='utf-8', newline='\n')
                    except OSError:
                        cache_write_failures += 1
                    deduped += 1

    if render_failures or legacy_theme_issues:
        emit_report(
            _render_failure_report(
                markdown_files=len(normalized_paths),
                files_with_blocks=files_with_blocks,
                total_blocks=total_blocks,
                rendered_invocations=len(render_tasks),
                skipped=skipped,
                deduped=deduped,
                render_failures=render_failures,
                legacy_theme_issues=legacy_theme_issues,
            ),
            level='error',
        )
        if cache_write_failures:
            emit_check_notice(
                'Mermaid render',
                notice='failed to update {0} cache file(s); unchanged blocks may re-render on the next run'.format(
                    cache_write_failures
                ),
            )
        return 1

    pruned = _prune_stale_scope_artifacts(
        output_dir=output_dir_path,
        artifact_index=artifact_index,
        scope_sources=scope_sources,
        expected_svg_names=expected_svg_names,
    )
    try:
        write_json_mapping(artifact_index_path, artifact_index)
    except OSError as exc:
        emit_check_error(
            'Mermaid render',
            reason='failed to write artifact index {0}: {1}'.format(
                format_path(artifact_index_path, repo),
                exc,
            ),
        )
        return 2

    if cache_write_failures:
        emit_check_notice(
            'Mermaid render',
            notice='failed to update {0} cache file(s); unchanged blocks may re-render on the next run'.format(
                cache_write_failures
            ),
        )
    emit_check_success(
        'Mermaid render',
        detail=_render_success_detail(
            total_blocks=total_blocks,
            rendered_invocations=len(render_tasks),
            skipped=skipped,
            deduped=deduped,
            pruned=pruned,
        ),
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
