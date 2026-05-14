"""Markdown formatting helpers for repo docs.

Responsibility: Resolve mdformat config and format markdown content.
Usage: Call format_markdown/resolve_mdformat_config_dir in documentation workflows;
repair missing formatter runtimes through the canonical host-env command plane.
Boundary: No filesystem writes; formatting is in-memory only.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import List
from typing import Mapping
from typing import Match
from typing import Optional
from typing import Tuple
from typing import Type

from di_effect_compat.runtime.attrs import define
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.boundaries.sdk import call_sdk
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.lint.paths.markdown import MDFORMAT_CONFIG
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state

# ============================================================================
# Types and Constants
# ============================================================================

_MDFORMAT_CONFIG_NAMES = (
    '.mdformat.toml',
    'mdformat.toml',
)
_MATH_BLOCK_RE = re.compile(r'\$\$.*?\$\$', re.DOTALL)
_HOST_ENV_APPLY_COMMAND = build_command_plane_tool_text('env.apply')
_HOST_ENV_PYTHON_ENSURE_COMMAND = build_command_plane_tool_text('env.python', '--ensure')

# ============================================================================
# Public API
# ============================================================================


def override_thematic_break_renderer() -> None:
    """Force mdformat to render thematic breaks as '---'."""
    renderer = _import_mdformat_module('mdformat.renderer')

    def hr(_node: object, _context: object) -> str:
        return '---'

    renderer.DEFAULT_RENDERERS = MappingProxyType(
        {**renderer.DEFAULT_RENDERERS, 'hr': hr},
    )


def resolve_mdformat_config_path(root: Path) -> Optional[Path]:
    """Return the tracked mdformat config file when present."""
    lint_config = root / MDFORMAT_CONFIG
    candidates = (
        lint_config,
        lint_config.with_name('.mdformat.toml'),
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def resolve_mdformat_config_dir(root: Path) -> Optional[Path]:
    """Return mdformat config directory when present."""
    config_path = resolve_mdformat_config_path(root)
    if config_path is not None:
        return config_path.parent
    return None


def ensure_mdformat_runtime(
    root: Path,
    *,
    probe_path: Optional[Path] = None,
    content: str = '# Formatter Runtime Probe\n',
    config_dir: Optional[Path] = None,
) -> None:
    """Fail early when the canonical mdformat runtime is unavailable."""
    candidate = probe_path or root / 'docs' / '_formatter_runtime_probe.md'
    effective_config_dir = (
        config_dir if config_dir is not None else resolve_mdformat_config_dir(root)
    )
    _ = format_markdown(candidate, content, config_dir=effective_config_dir)


def format_markdown(
    path: Path,
    content: str,
    *,
    config_dir: Optional[Path],
    config_path: Optional[Path] = None,
) -> str:
    """Format markdown text using repo config."""
    try:
        runtime = _load_mdformat_runtime()
    except ModuleNotFoundError as exc:
        raise _build_mdformat_runtime_error(exc) from exc
    try:
        toml_opts, _ = _read_cached_toml_opts(
            config_dir=config_dir or path.parent,
            config_path=config_path,
        )
    except runtime.invalid_conf_error as exc:
        raise RuntimeError(str(exc)) from exc
    opts = {**runtime.default_opts, **toml_opts}
    extensions_value = opts.get('extensions')
    codeformatters_value = opts.get('codeformatters')
    extensions = (
        list(runtime.plugins.PARSER_EXTENSIONS)
        if extensions_value is None
        else _string_list(extensions_value)
    )
    codeformatters = (
        list(runtime.plugins.CODEFORMATTERS)
        if codeformatters_value is None
        else _string_list(codeformatters_value)
    )
    protected_content, protected_math_blocks = _protect_math_blocks(content)

    try:
        formatted = str(
            call_sdk(
                runtime.api.text,
                protected_content,
                options=opts,
                extensions=extensions,
                codeformatters=codeformatters,
                _filename=str(path),
            )
        )
    except ModuleNotFoundError as exc:
        raise _build_mdformat_runtime_error(exc) from exc
    except KeyError as exc:
        raise _build_mdformat_plugin_error(exc) from exc
    restored = _restore_math_blocks(formatted, protected_math_blocks)
    normalized = _collapse_extra_blank_lines(restored)
    stabilized = _restore_required_blank_lines(normalized)
    newline = runtime.detect_newline_type(content, opts['end_of_line'])
    return stabilized.replace('\n', newline)


def format_strict_markdown(
    path: Path,
    content: str,
    *,
    config_dir: Optional[Path],
    config_path: Optional[Path] = None,
) -> str:
    """Format Markdown with the full repository strict-format pipeline."""
    formatted = format_markdown(
        path,
        content,
        config_dir=config_dir,
        config_path=config_path,
    )
    from di_effect_tooling.docs.normalize.markdown.line_breaks import normalize_markdown_line_breaks

    normalized, _changed = normalize_markdown_line_breaks(formatted)
    return normalized


def format_strict_markdown_with_runtime_fallback(
    path: Path,
    content: str,
    *,
    config_dir: Optional[Path],
    config_path: Optional[Path] = None,
) -> str:
    """Format strict Markdown when mdformat is installed; otherwise preserve text."""
    try:
        return format_strict_markdown(
            path,
            content,
            config_dir=config_dir,
            config_path=config_path,
        )
    except RuntimeError as exc:
        if not mdformat_runtime_unavailable(exc):
            raise
        return content if content.endswith('\n') else content + '\n'


def mdformat_runtime_unavailable(exc: RuntimeError) -> bool:
    """Return whether one formatting failure is a missing-mdformat runtime."""
    return str(exc).startswith('mdformat runtime is unavailable in the current interpreter ')


# ============================================================================
# Private Helpers
# ============================================================================


def _string_list(value: object) -> List[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item) for item in value]


def _import_mdformat_module(module_name: str) -> DynamicValue:
    return as_dynamic(importlib.import_module(module_name))


@frozen
class _MdformatRuntime:
    plugins: DynamicValue
    api: DynamicValue
    conf: DynamicValue
    util: DynamicValue
    default_opts: Mapping[str, object]
    invalid_conf_error: Type[Exception]
    detect_newline_type: DynamicValue


def _load_mdformat_runtime() -> _MdformatRuntime:
    return _load_mdformat_runtime_keyed(id(importlib.import_module))


@lru_cache(maxsize=4)
def _load_mdformat_runtime_keyed(import_module_identity: int) -> _MdformatRuntime:
    _ = import_module_identity
    mdformat_plugins = _import_mdformat_module('mdformat.plugins')
    mdformat_api = _import_mdformat_module('mdformat._api')
    mdformat_conf = _import_mdformat_module('mdformat._conf')
    mdformat_util = _import_mdformat_module('mdformat._util')
    override_thematic_break_renderer()
    return _MdformatRuntime(
        plugins=mdformat_plugins,
        api=mdformat_api,
        conf=mdformat_conf,
        util=mdformat_util,
        default_opts=mdformat_conf.DEFAULT_OPTS,
        invalid_conf_error=mdformat_conf.InvalidConfError,
        detect_newline_type=mdformat_util.detect_newline_type,
    )


def _build_mdformat_runtime_error(exc: ModuleNotFoundError) -> RuntimeError:
    missing = str(getattr(exc, 'name', '') or '').strip() or 'mdformat runtime dependency'
    return RuntimeError(
        'mdformat runtime is unavailable in the current interpreter '
        f'(missing module: {missing}). {_mdformat_host_env_hint()}'
    )


def _build_mdformat_plugin_error(exc: KeyError) -> RuntimeError:
    missing = str(exc.args[0] if exc.args else 'mdformat plugin').strip() or 'mdformat plugin'
    return RuntimeError(
        'mdformat runtime is unavailable in the current interpreter '
        f'(missing plugin: {missing}). {_mdformat_host_env_hint()}'
    )


def _mdformat_host_env_hint() -> str:
    return (
        f'Refresh the canonical host env with "{_HOST_ENV_APPLY_COMMAND}" and rerun '
        f'the command with the interpreter from "{_HOST_ENV_PYTHON_ENSURE_COMMAND}".'
    )


def _read_toml_opts(
    mdformat_conf: DynamicValue,
    *,
    config_dir: Path,
    config_path: Optional[Path],
) -> Tuple[Mapping[str, object], Optional[Path]]:
    if config_path is not None:
        return _read_explicit_toml_opts(mdformat_conf, config_path)
    return _read_supported_toml_opts(mdformat_conf, config_dir)


def _read_cached_toml_opts(
    *,
    config_dir: Path,
    config_path: Optional[Path],
) -> Tuple[Mapping[str, object], Optional[Path]]:
    return _read_cached_toml_opts_keyed(
        _path_cache_key(config_dir),
        _optional_path_cache_key(config_path),
        _toml_opts_cache_token(config_dir=config_dir, config_path=config_path),
    )


@lru_cache(maxsize=32)
def _read_cached_toml_opts_keyed(
    config_dir_key: str,
    config_path_key: str,
    cache_token: Tuple[str, ...],
) -> Tuple[Mapping[str, object], Optional[Path]]:
    _ = cache_token
    runtime = _load_mdformat_runtime()
    config_dir = Path(config_dir_key)
    config_path = Path(config_path_key) if config_path_key else None
    return _read_toml_opts(
        runtime.conf,
        config_dir=config_dir,
        config_path=config_path,
    )


def _toml_opts_cache_token(
    *,
    config_dir: Path,
    config_path: Optional[Path],
) -> Tuple[str, ...]:
    if config_path is not None and not config_path.is_dir():
        return (_path_stat_cache_token(config_path),)
    return tuple(
        _path_stat_cache_token(directory / name)
        for directory in _config_search_dirs(config_path or config_dir)
        for name in _MDFORMAT_CONFIG_NAMES
    )


def _path_cache_key(path: Path) -> str:
    try:
        return path.resolve().as_posix()
    except OSError:
        return path.as_posix()


def _optional_path_cache_key(path: Optional[Path]) -> str:
    return '' if path is None else _path_cache_key(path)


def _path_stat_cache_token(path: Path) -> str:
    try:
        stat = path.stat()
    except OSError:
        return path.as_posix() + ':missing'
    return f'{path.as_posix()}:{stat.st_mtime_ns}:{stat.st_size}'


def _read_explicit_toml_opts(
    mdformat_conf: DynamicValue,
    config_path: Path,
) -> Tuple[Mapping[str, object], Optional[Path]]:
    if config_path.is_dir():
        return _read_supported_toml_opts(mdformat_conf, config_path)
    if not config_path.exists():
        message = f'mdformat config not found: {config_path}'
        raise RuntimeError(message)
    return _load_toml_opts(mdformat_conf, config_path)


def _read_supported_toml_opts(
    mdformat_conf: DynamicValue,
    config_dir: Path,
) -> Tuple[Mapping[str, object], Optional[Path]]:
    for directory in _config_search_dirs(config_dir):
        for name in _MDFORMAT_CONFIG_NAMES:
            config_path = directory / name
            if not config_path.is_file():
                continue
            return _load_toml_opts(mdformat_conf, config_path)
    return {}, None


def _config_search_dirs(config_dir: Path) -> Tuple[Path, ...]:
    return tuple(Path(key) for key in _config_search_dir_keys(_path_cache_key(config_dir)))


@lru_cache(maxsize=128)
def _config_search_dir_keys(config_dir_key: str) -> Tuple[str, ...]:
    dirs: List[str] = []
    current = Path(config_dir_key)
    while True:
        dirs.append(current.as_posix())
        parent = current.parent
        if parent == current:
            return tuple(dirs)
        current = parent


def _load_toml_opts(
    mdformat_conf: DynamicValue,
    config_path: Path,
) -> Tuple[Mapping[str, object], Optional[Path]]:
    invalid_conf_error = mdformat_conf.InvalidConfError
    validate_keys = mdformat_conf._validate_keys
    validate_values = mdformat_conf._validate_values
    try:
        toml_opts = load_toml_mapping(config_path)
    except (TypeError, ValueError) as exc:
        message = f'Invalid TOML syntax: {exc}'
        raise invalid_conf_error(message) from exc
    validate_keys(toml_opts, config_path)
    validate_values(toml_opts, config_path)
    return toml_opts, config_path


def _protect_math_blocks(markdown: str) -> Tuple[str, List[str]]:
    blocks: List[str] = []

    def _replace(match: Match[str]) -> str:
        idx = len(blocks)
        blocks.append(match.group(0))
        return f'@@DI_EFFECT_MATH_BLOCK_{idx}@@'

    protected = _MATH_BLOCK_RE.sub(_replace, markdown)
    return protected, blocks


def _restore_math_blocks(markdown: str, blocks: List[str]) -> str:
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace(f'@@DI_EFFECT_MATH_BLOCK_{idx}@@', block)
    return restored


@define(slots=True)
class _MarkdownProtectionState:
    in_frontmatter: bool = False
    fence: Optional[str] = None
    fence_len: int = 0

    def consume_collapsed(self, idx: int, stripped: str, line: str, lines: List[str]) -> bool:
        if self._consume_frontmatter(idx, stripped, line, lines):
            return True
        is_fence = self._consume_fence_line(line)
        if not is_fence and self.fence is None:
            return False
        lines.append(line)
        return True

    def consume_restored(
        self,
        idx: int,
        stripped: str,
        line: str,
        lines: List[str],
        *,
        next_nonblank: str,
    ) -> Optional[str]:
        if self._consume_frontmatter(idx, stripped, line, lines):
            return 'frontmatter'
        active_fence = self.fence
        is_fence = self._consume_fence_line(line)
        if not is_fence:
            if self.fence is not None:
                lines.append(line)
                return ''
            return None
        if active_fence is None:
            _append_required_blank_line(lines)
            lines.append(line)
            return 'opening_fence'
        if self.fence is not None:
            lines.append(line)
            return ''
        lines.append(line)
        if next_nonblank:
            _append_required_blank_line(lines)
        return 'closing_fence'

    def _consume_frontmatter(
        self,
        idx: int,
        stripped: str,
        line: str,
        lines: List[str],
    ) -> bool:
        if idx == 0 and stripped == '---':
            lines.append(line)
            self.in_frontmatter = True
            return True
        if not self.in_frontmatter:
            return False
        lines.append(line)
        self.in_frontmatter = stripped != '---'
        return True

    def _consume_fence_line(self, line: str) -> bool:
        self.fence, self.fence_len, is_fence = update_fence_state(
            line,
            self.fence,
            self.fence_len,
        )
        return is_fence


def _build_next_nonblank_lines(lines: List[str]) -> List[str]:
    next_nonblank = [''] * len(lines)
    future_nonblank = ''
    for idx in range(len(lines) - 1, -1, -1):
        next_nonblank[idx] = future_nonblank
        if lines[idx].strip():
            future_nonblank = lines[idx]
    return next_nonblank


def _collapse_extra_blank_lines(markdown: str) -> str:
    if '\n\n' not in markdown:
        return markdown

    lines = markdown.split('\n')
    next_nonblank_lines = _build_next_nonblank_lines(lines)
    collapsed: List[str] = []
    protected = _MarkdownProtectionState()
    current_list_item: Optional[Tuple[str, int]] = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if protected.consume_collapsed(idx, stripped, line, collapsed):
            continue
        if stripped:
            collapsed.append(line)
            parsed = _parse_list_item(line)
            if parsed is not None:
                current_list_item = parsed
            elif current_list_item is None or not _line_continues_list_item(
                line, current_list_item
            ):
                current_list_item = None
            continue

        if not collapsed or not collapsed[-1].strip():
            continue
        if current_list_item is not None and current_list_item == _parse_list_item(
            next_nonblank_lines[idx]
        ):
            continue
        collapsed.append(line)

    return '\n'.join(collapsed)


def _restore_required_blank_lines(markdown: str) -> str:
    if '\n' not in markdown:
        return markdown

    lines = markdown.split('\n')
    restored: List[str] = []
    protected = _MarkdownProtectionState()
    previous_kind = ''
    previous_list_item: Optional[Tuple[str, int]] = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        next_nonblank = _next_nonblank_line(lines, start=idx + 1)
        protected_kind = protected.consume_restored(
            idx,
            stripped,
            line,
            restored,
            next_nonblank=next_nonblank,
        )
        if protected_kind is not None:
            if protected_kind:
                previous_kind = protected_kind
                previous_list_item = None
            continue

        if not stripped:
            _append_optional_blank_line(restored, line)
            continue
        current_list_item = _parse_list_item(line)
        if current_list_item is not None:
            if _needs_blank_before_list(
                restored,
                previous_kind=previous_kind,
                previous_list_item=previous_list_item,
                current_list_item=current_list_item,
            ):
                restored.append('')
            restored.append(line)
            previous_kind = 'list'
            previous_list_item = current_list_item
            continue
        if (
            previous_kind == 'list'
            and previous_list_item is not None
            and _line_continues_list_item(line, previous_list_item)
        ):
            restored.append(line)
            continue
        if _needs_blank_before_other(
            restored,
            previous_kind=previous_kind,
            previous_list_item=previous_list_item,
            current_line=line,
        ):
            restored.append('')
        restored.append(line)
        previous_kind = 'other'
        previous_list_item = None

    return '\n'.join(restored)


def _append_required_blank_line(lines: List[str]) -> None:
    if not lines:
        return
    if lines[-1].strip():
        lines.append('')


def _append_optional_blank_line(lines: List[str], line: str) -> None:
    if not lines:
        return
    if lines[-1].strip():
        lines.append(line)


def _next_nonblank_line(lines: List[str], *, start: int) -> str:
    for idx in range(start, len(lines)):
        if lines[idx].strip():
            return lines[idx]
    return ''


def _parse_list_item(line: str) -> Optional[Tuple[str, int]]:
    match = _LIST_ITEM_RE.match(line)
    if match is None:
        return None
    indent = len(match.group('indent'))
    marker_kind = 'ul' if match.group('ul') else 'ol'
    return marker_kind, indent


def _leading_indent_width(line: str) -> int:
    return len(line) - len(line.lstrip())


def _line_continues_list_item(line: str, list_item: Tuple[str, int]) -> bool:
    return _leading_indent_width(line) > list_item[1]


def _needs_blank_before_list(
    lines: List[str],
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
    current_list_item: Tuple[str, int],
) -> bool:
    if not lines or not lines[-1].strip():
        return False
    if previous_kind == 'closing_fence':
        return True
    if previous_kind != 'list':
        return True
    return previous_list_item != current_list_item


def _needs_blank_before_other(
    lines: List[str],
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
    current_line: str,
) -> bool:
    if not lines or not lines[-1].strip():
        return False
    if previous_kind == 'closing_fence':
        return True
    if previous_kind != 'list' or previous_list_item is None:
        return False
    return _leading_indent_width(current_line) <= previous_list_item[1]


# ============================================================================
# Module State
# ============================================================================

_LIST_ITEM_RE = re.compile(r'^(?P<indent>\s*)(?:(?P<ul>[-*+])\s+|(?P<ol>\d+\.)\s+)')
