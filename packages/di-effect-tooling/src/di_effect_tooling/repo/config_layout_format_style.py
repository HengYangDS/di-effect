"""Format-style consistency helpers for config-layout checks.

Responsibility: validate formatter configs against the tracked format-style policy.
Usage: imported by config-layout checks and focused unit tests.
Boundary: filesystem reads scoped to repo config files only; no mutation, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import csv
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.lint.paths import LINT_DIR
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.paths import MDFORMAT_CONFIG

# ============================================================================
# Exports
# ============================================================================

__all__ = ['check_format_style_consistency']

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
MULTILINE_ARRAY_MIN_ITEMS_FLOOR = 2


class _TomlArrayParserState:
    """Mutable parser state for top-level TOML array splitting."""

    def __init__(self) -> None:
        self.quote: Optional[str] = None
        self.escape = False
        self.square_depth = 0
        self.curly_depth = 0
        self.paren_depth = 0

    def at_top_level(self) -> bool:
        """Return whether the parser is at top-level item scope.

        Returns:
            bool: True when no nested TOML container is currently open.
        """
        return self.square_depth == 0 and self.curly_depth == 0 and self.paren_depth == 0


# ============================================================================
# Public API
# ============================================================================


def check_format_style_consistency(root: Path) -> list:
    """Check style profile consistency across formatter configs.

    Args:
        root (Path): Repository root used to resolve tracked formatter config files.

    Returns:
        list: Human-readable consistency issues across formatter configurations.
    """
    issues = []
    style_path = root / LINT_DIR / 'toml' / 'format-style.toml'
    taplo_path = root / LINT_DIR / 'toml' / 'taplo.toml'
    pre_commit_path = root / ROOT_PRE_COMMIT

    style_payload = _load_toml_payload(style_path, issues, label='format style profile')
    taplo_payload = _load_toml_payload(taplo_path, issues, label='taplo config')
    if style_payload is None or taplo_payload is None:
        return issues

    style_global = _table(style_payload, 'global')
    style_principles = _table(style_payload, 'principles')
    style_toml = _table(style_payload, 'toml')
    style_json = _table(style_payload, 'json')
    style_yaml = _table(style_payload, 'yaml')
    style_markdown = _table(style_payload, 'markdown')
    taplo_formatting = _table(taplo_payload, 'formatting')

    mdformat_path = root / MDFORMAT_CONFIG
    mdformat_payload = _load_toml_payload(mdformat_path, issues, label='mdformat config')

    markdownlint_path = root / MARKDOWNLINT_CONFIG
    markdownlint_payload = _load_yaml_payload(
        markdownlint_path,
        issues,
        label='markdownlint config',
    )

    yamllint_path = root / LINT_DIR / 'yaml' / 'yamllint.yaml'
    yamllint_payload = _load_yaml_payload(
        yamllint_path,
        issues,
        label='yamllint config',
    )

    style_column = _int_value(style_global, 'column_width')
    taplo_column = _int_value(taplo_formatting, 'column_width')
    if style_column is not None and taplo_column is not None and style_column != taplo_column:
        issues.append(
            'taplo column_width must match .config/lint/toml/format-style.toml [global.column_width]'
        )

    style_indent = _int_value(style_global, 'indent')
    taplo_indent = _indent_size(_str_value(taplo_formatting, 'indent_string'))
    if style_indent is not None and taplo_indent is not None and style_indent != taplo_indent:
        issues.append(
            'taplo indent_string width must match .config/lint/toml/format-style.toml [global.indent]'
        )

    _check_bool_match(
        issues,
        style_toml,
        'reorder_keys',
        taplo_formatting,
        'reorder_keys',
        'taplo reorder_keys',
    )
    _check_bool_match(
        issues,
        style_toml,
        'align_entries',
        taplo_formatting,
        'align_entries',
        'taplo align_entries',
    )
    _check_bool_match(
        issues,
        style_toml,
        'trailing_comma',
        taplo_formatting,
        'trailing_comma',
        'taplo trailing_comma',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_trailing_comma',
        taplo_formatting,
        'array_trailing_comma',
        'taplo array_trailing_comma',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_expand',
        taplo_formatting,
        'array_auto_expand',
        'taplo array_auto_expand',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_collapse',
        taplo_formatting,
        'array_auto_collapse',
        'taplo array_auto_collapse',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_arrays',
        taplo_formatting,
        'compact_arrays',
        'taplo compact_arrays',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_inline_tables',
        taplo_formatting,
        'compact_inline_tables',
        'taplo compact_inline_tables',
    )
    _check_bool_match(
        issues,
        style_toml,
        'inline_table_expand',
        taplo_formatting,
        'inline_table_expand',
        'taplo inline_table_expand',
    )
    _check_int_match(
        issues,
        style_toml,
        'allowed_blank_lines',
        taplo_formatting,
        'allowed_blank_lines',
        'taplo allowed_blank_lines',
    )
    _check_bool_match(
        issues,
        style_global,
        'final_newline',
        taplo_formatting,
        'trailing_newline',
        'taplo trailing_newline',
    )
    _check_taplo_newline_mode(issues, style_global, taplo_formatting)
    _check_principle_consistency(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
        style_json=style_json,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_lint_toml_inline_arrays(issues, root, style_toml)
    _check_markdown_style_consistency(issues, style_global, style_markdown, mdformat_payload)
    _check_markdownlint_style_consistency(issues, style_markdown, markdownlint_payload)
    _check_yamllint_style_consistency(issues, style_yaml, yamllint_payload)

    if not pre_commit_path.exists():
        return issues
    pre_commit_text = read_text(pre_commit_path, encoding='utf-8')
    pre_commit_hooks = _collect_pre_commit_hooks(pre_commit_text)
    _check_pre_commit_json_style(issues, style_json, pre_commit_hooks)
    _check_pre_commit_yaml_style(issues, style_yaml, pre_commit_hooks)
    _check_pre_commit_line_endings(issues, style_global, pre_commit_hooks)
    _check_pre_commit_final_newline(issues, style_global, pre_commit_hooks)
    return issues


def _load_toml_payload(path: Path, issues: list, *, label: str) -> Optional[object]:
    """Load TOML payload and collect parse issues.

    Args:
        path (Path): TOML file path to load.
        issues (list): Mutable issue list updated on failure.
        label (str): Human-readable config label for diagnostics.

    Returns:
        Optional[object]: Parsed TOML payload, or ``None`` when the file is missing or invalid.
    """
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        payload: object = tomllib.loads(read_text(path, encoding='utf-8-sig'))
        return payload
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None


def _load_yaml_payload(path: Path, issues: list, *, label: str) -> Optional[object]:
    """Load YAML payload and collect parse issues.

    Args:
        path (Path): YAML file path to load.
        issues (list): Mutable issue list updated on failure.
        label (str): Human-readable config label for diagnostics.

    Returns:
        Optional[object]: Parsed YAML payload, normalized empty dict, or ``None`` on failure.
    """
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        import yaml  # type: ignore[import]

        payload = cast(object, yaml.safe_load(read_text(path, encoding='utf-8')))
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None
    if payload is None:
        return {}
    if isinstance(payload, dict):
        return payload
    issues.append(f'Invalid {label}: {path.as_posix()}')
    return None


def _table(payload: object, key: str) -> dict:
    """Return table payload when present.

    Args:
        payload (object): Parent payload expected to be dict-like.
        key (str): Table key to resolve.

    Returns:
        dict: Nested table payload, or an empty dict when missing.
    """
    if isinstance(payload, dict):
        table = payload.get(key)
        if isinstance(table, dict):
            return table
    return {}


def _int_value(payload: dict, key: str) -> Optional[int]:
    """Return integer value when present and valid.

    Args:
        payload (dict): Mapping to inspect.
        key (str): Key to resolve.

    Returns:
        Optional[int]: Integer value for ``key``, or ``None`` when invalid.
    """
    value = payload.get(key)
    if isinstance(value, int):
        return value
    return None


def _str_value(payload: dict, key: str) -> Optional[str]:
    """Return string value when present and valid.

    Args:
        payload (dict): Mapping to inspect.
        key (str): Key to resolve.

    Returns:
        Optional[str]: String value for ``key``, or ``None`` when invalid.
    """
    value = payload.get(key)
    if isinstance(value, str):
        return value
    return None


def _bool_value(payload: dict, key: str) -> Optional[bool]:
    """Return boolean value when present and valid.

    Args:
        payload (dict): Mapping to inspect.
        key (str): Key to resolve.

    Returns:
        Optional[bool]: Boolean value for ``key``, or ``None`` when invalid.
    """
    value = payload.get(key)
    if isinstance(value, bool):
        return value
    return None


def _indent_size(value: object) -> Optional[int]:
    """Return indent width from indent string.

    Args:
        value (object): Raw indent-string value.

    Returns:
        Optional[int]: Space-only indent width, or ``None`` when invalid.
    """
    if not isinstance(value, str):
        return None
    if value and all(ch == ' ' for ch in value):
        return len(value)
    return None


def _check_bool_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check boolean value equality between style and target tables.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        left (dict): Source style payload.
        left_key (str): Key resolved from the source payload.
        right (dict): Target formatter payload.
        right_key (str): Key resolved from the target payload.
        label (str): Human-readable mismatch label.
    """
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_bool_value,
        reference_key=left_key,
    )


def _check_int_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check integer value equality between style and target tables.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        left (dict): Source style payload.
        left_key (str): Key resolved from the source payload.
        right (dict): Target formatter payload.
        right_key (str): Key resolved from the target payload.
        label (str): Human-readable mismatch label.
    """
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_int_value,
        reference_key=left_key,
    )


def _check_str_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    section: str = 'toml',
) -> None:
    """Check string value equality between style and target tables.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        left (dict): Source style payload.
        left_key (str): Key resolved from the source payload.
        right (dict): Target formatter payload.
        right_key (str): Key resolved from the target payload.
        label (str): Human-readable mismatch label.
        section (str): Source style section name used in diagnostics.
    """
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_str_value,
        reference_key=f'{section}.{left_key}',
    )


def _check_scalar_match(
    issues: list,
    *,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    value_extractor: Callable[[dict, str], object],
    reference_key: str,
) -> None:
    """Check scalar equality between style and target tables.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        left (dict): Source style payload.
        left_key (str): Key resolved from the source payload.
        right (dict): Target formatter payload.
        right_key (str): Key resolved from the target payload.
        label (str): Human-readable mismatch label.
        value_extractor (Callable[[dict, str], object]): Value extractor for the compared field.
        reference_key (str): Source reference key used in mismatch diagnostics.
    """
    left_value = value_extractor(left, left_key)
    right_value = value_extractor(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match .config/lint/toml/format-style.toml [{reference_key}]')


def _check_taplo_newline_mode(issues: list, style_global: dict, taplo_formatting: dict) -> None:
    """Check taplo newline mode against format-style newline policy.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_global (dict): Global style settings.
        taplo_formatting (dict): Taplo formatting settings.
    """
    newline = _str_value(style_global, 'newline')
    taplo_crlf = _bool_value(taplo_formatting, 'crlf')
    if newline is None or taplo_crlf is None:
        return
    expected_crlf = newline.lower() == 'crlf'
    if taplo_crlf != expected_crlf:
        issues.append('taplo crlf must match .config/lint/toml/format-style.toml [global.newline]')


def _check_principle_consistency(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
    style_json: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    """Validate abstract style principles against concrete style settings.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_global (dict): Global style settings.
        style_toml (dict): TOML style settings.
        style_json (dict): JSON style settings.
        style_yaml (dict): YAML style settings.
        style_markdown (dict): Markdown style settings.
    """
    _check_tiered_line_width_principle(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_stable_order_principle(
        issues,
        style_principles=style_principles,
        style_toml=style_toml,
        style_json=style_json,
    )
    _check_multiline_structures_principle(
        issues,
        style_principles=style_principles,
        style_toml=style_toml,
    )
    _check_deterministic_lists_principle(
        issues,
        style_principles=style_principles,
        style_markdown=style_markdown,
    )
    _check_low_noise_whitespace_principle(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
    )


def _check_tiered_line_width_principle(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    """Validate tiered line-width ordering across format domains.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_global (dict): Global style settings.
        style_yaml (dict): YAML style settings.
        style_markdown (dict): Markdown style settings.
    """
    if not _bool_value(style_principles, 'tiered_line_width'):
        return
    markdown_width = _int_value(style_markdown, 'line_length')
    global_width = _int_value(style_global, 'column_width')
    yaml_width = _int_value(style_yaml, 'line_length')
    if markdown_width is None or global_width is None or yaml_width is None:
        return
    if markdown_width <= global_width <= yaml_width:
        return
    issues.append(
        'principles.tiered_line_width requires markdown.line_length <= global.column_width <= yaml.line_length'
    )


def _check_stable_order_principle(
    issues: list,
    *,
    style_principles: dict,
    style_toml: dict,
    style_json: dict,
) -> None:
    """Validate stable-order settings for TOML and JSON formatters.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_toml (dict): TOML style settings.
        style_json (dict): JSON style settings.
    """
    if not _bool_value(style_principles, 'stable_order'):
        return
    if _bool_value(style_toml, 'reorder_keys') is True:
        issues.append('principles.stable_order requires toml.reorder_keys = false')
    if _bool_value(style_json, 'sort_keys') is True:
        issues.append('principles.stable_order requires json.sort_keys = false')


def _check_multiline_structures_principle(
    issues: list,
    *,
    style_principles: dict,
    style_toml: dict,
) -> None:
    """Validate multiline-structure settings for TOML formatters.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_toml (dict): TOML style settings.
    """
    if not _bool_value(style_principles, 'multiline_structures'):
        return
    if _bool_value(style_toml, 'array_auto_collapse') is not False:
        issues.append('principles.multiline_structures requires toml.array_auto_collapse = false')
    min_items = _int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None:
        return
    if min_items < MULTILINE_ARRAY_MIN_ITEMS_FLOOR:
        issues.append(
            'principles.multiline_structures requires toml.multiline_arrays_min_items >= 2'
        )


def _check_deterministic_lists_principle(
    issues: list,
    *,
    style_principles: dict,
    style_markdown: dict,
) -> None:
    """Validate deterministic markdown list style settings.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_markdown (dict): Markdown style settings.
    """
    if not _bool_value(style_principles, 'deterministic_lists'):
        return
    if _str_value(style_markdown, 'ordered_list_style') != 'one':
        issues.append('principles.deterministic_lists requires markdown.ordered_list_style = "one"')
    if _str_value(style_markdown, 'unordered_list_style') != 'dash':
        issues.append(
            'principles.deterministic_lists requires markdown.unordered_list_style = "dash"'
        )


def _check_low_noise_whitespace_principle(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
) -> None:
    """Validate whitespace-noise reduction settings.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_principles (dict): Principle-level style settings.
        style_global (dict): Global style settings.
        style_toml (dict): TOML style settings.
    """
    if not _bool_value(style_principles, 'low_noise_whitespace'):
        return
    blank_lines = _int_value(style_toml, 'allowed_blank_lines')
    if blank_lines is not None and blank_lines > 1:
        issues.append('principles.low_noise_whitespace requires toml.allowed_blank_lines <= 1')
    if _bool_value(style_global, 'final_newline') is not True:
        issues.append('principles.low_noise_whitespace requires global.final_newline = true')


def _check_lint_toml_inline_arrays(issues: list, root: Path, style_toml: dict) -> None:
    """Require multi-item inline arrays to use multiline form in lint TOML configs.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        root (Path): Repository root used to scan lint TOML files.
        style_toml (dict): TOML style settings.
    """
    min_items = _int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None or min_items < MULTILINE_ARRAY_MIN_ITEMS_FLOOR:
        return

    lint_root = root / LINT_DIR
    if not lint_root.exists():
        return

    for path in sorted(lint_root.rglob('*.toml')):
        rel = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, line in enumerate(text.splitlines(), 1):
            if _line_has_multi_item_inline_array(line, min_items):
                issues.append(
                    f'{rel.as_posix()}:{line_no} inline arrays with >= {min_items} items must be multiline'
                )


def _line_has_multi_item_inline_array(line: str, min_items: int) -> bool:
    """Return whether a TOML assignment line has an inline array with ``min_items`` or more.

    Args:
        line (str): TOML assignment line to inspect.
        min_items (int): Minimum inline-array item count that should trigger a violation.

    Returns:
        bool: True when the line contains a qualifying inline array.
    """
    content = _extract_inline_array_content(line)
    if content is None:
        return False
    return len(_split_toml_array_items(content)) >= min_items


def _extract_inline_array_content(line: str) -> Optional[str]:
    """Return inline array content for assignment lines, otherwise ``None``.

    Args:
        line (str): TOML assignment line to inspect.

    Returns:
        Optional[str]: Inline-array content without outer brackets when present.
    """
    source = _strip_toml_comment(line)
    assign_index = _find_unquoted_char(source, '=')
    if assign_index < 0:
        return None
    rhs = source[assign_index + 1 :].strip()
    if not rhs.startswith('['):
        return None

    end_index = _find_matching_bracket(rhs, 0)
    if end_index <= 0:
        return None

    trailing = rhs[end_index + 1 :].strip()
    if trailing:
        return None
    return rhs[1:end_index]


def _find_unquoted_char(text: str, token: str) -> int:
    """Return first unquoted token index in text, or ``-1`` when missing.

    Args:
        text (str): Source text to scan.
        token (str): Single-character token to find.

    Returns:
        int: Index of the first unquoted token, or ``-1`` when not found.
    """
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(text):
        if quote is None:
            if ch in {'"', "'"}:
                quote = ch
                continue
            if ch == token:
                return idx
            continue

        if quote == '"' and ch == '\\' and not escape:
            escape = True
            continue
        if ch == quote and (quote != '"' or not escape):
            quote = None
        escape = False
    return -1


def _find_matching_bracket(text: str, start: int) -> int:
    """Return the index of the matching bracket for ``text[start] == '['``.

    Args:
        text (str): Source text to scan.
        start (int): Index of the opening ``[`` character.

    Returns:
        int: Matching closing bracket index, or ``-1`` when no match is found.
    """
    quote: Optional[str] = None
    escape = False
    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '[':
            depth += 1
            continue
        if ch == ']':
            depth -= 1
            if depth == 0:
                return idx
            continue
    return -1


def _strip_toml_comment(line: str) -> str:
    """Strip TOML comment marker (`#`) unless inside a quoted string.

    Args:
        line (str): TOML line to normalize.

    Returns:
        str: TOML line without its trailing unquoted comment.
    """
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(line):
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '#':
            return line[:idx]
    return line


def _split_toml_array_items(content: str) -> List[str]:
    """Split a TOML array content string into top-level items.

    Args:
        content (str): TOML array content without surrounding brackets.

    Returns:
        List[str]: Top-level TOML array items in source order.
    """
    items: List[str] = []
    chunk: List[str] = []
    state = _TomlArrayParserState()

    for ch in content:
        if _consume_quoted_toml_char(state, chunk, ch):
            continue
        if _start_toml_quote(state, chunk, ch):
            continue
        if _consume_toml_container_char(state, chunk, ch):
            continue
        if ch == ',' and state.at_top_level():
            _append_toml_array_item(items, chunk)
            chunk = []
            continue
        chunk.append(ch)

    _append_toml_array_item(items, chunk)
    return items


def _consume_quoted_toml_char(
    state: _TomlArrayParserState,
    chunk: List[str],
    ch: str,
) -> bool:
    """Append quoted chars while maintaining escape state.

    Args:
        state (_TomlArrayParserState): Mutable parser state.
        chunk (List[str]): Current output chunk being accumulated.
        ch (str): Current character to consume.

    Returns:
        bool: True when the character was consumed as part of a quoted string.
    """
    if state.quote is None:
        return False
    chunk.append(ch)
    if state.quote == '"' and ch == '\\' and not state.escape:
        state.escape = True
        return True
    if ch == state.quote and (state.quote != '"' or not state.escape):
        state.quote = None
    state.escape = False
    return True


def _start_toml_quote(
    state: _TomlArrayParserState,
    chunk: List[str],
    ch: str,
) -> bool:
    """Start a TOML string quote when encountered.

    Args:
        state (_TomlArrayParserState): Mutable parser state.
        chunk (List[str]): Current output chunk being accumulated.
        ch (str): Current character to consume.

    Returns:
        bool: True when the character opened a TOML quote.
    """
    if ch not in {'"', "'"}:
        return False
    state.quote = ch
    chunk.append(ch)
    return True


def _consume_toml_container_char(
    state: _TomlArrayParserState,
    chunk: List[str],
    ch: str,
) -> bool:
    """Track nested TOML container depth for one character.

    Args:
        state (_TomlArrayParserState): Mutable parser state.
        chunk (List[str]): Current output chunk being accumulated.
        ch (str): Current character to consume.

    Returns:
        bool: True when the character updated TOML container depth.
    """
    if ch == '[':
        state.square_depth += 1
    elif ch == ']':
        state.square_depth = max(0, state.square_depth - 1)
    elif ch == '{':
        state.curly_depth += 1
    elif ch == '}':
        state.curly_depth = max(0, state.curly_depth - 1)
    elif ch == '(':
        state.paren_depth += 1
    elif ch == ')':
        state.paren_depth = max(0, state.paren_depth - 1)
    else:
        return False
    chunk.append(ch)
    return True


def _append_toml_array_item(items: List[str], chunk: List[str]) -> None:
    """Append one stripped TOML array item when non-empty.

    Args:
        items (List[str]): Parsed item list to extend.
        chunk (List[str]): Current raw item chunk.
    """
    value = ''.join(chunk).strip()
    if value:
        items.append(value)


def _rule_table(payload: object, rule_key: str) -> dict:
    """Return markdownlint rule table from config payload.

    Args:
        payload (object): Markdownlint config payload.
        rule_key (str): Rule key to resolve.

    Returns:
        dict: Rule payload, or an empty dict when missing.
    """
    config = _table(payload, 'config')
    return _table(config, rule_key)


def _check_markdown_style_consistency(
    issues: list,
    style_global: dict,
    style_markdown: dict,
    mdformat_payload: object,
) -> None:
    """Check mdformat config against markdown and global style profile.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_global (dict): Global style settings.
        style_markdown (dict): Markdown style settings.
        mdformat_payload (object): Parsed mdformat config payload.
    """
    if not isinstance(mdformat_payload, dict):
        return

    style_line = _int_value(style_markdown, 'line_length')
    md_wrap = _int_value(mdformat_payload, 'wrap')
    if style_line is not None and md_wrap is not None and style_line != md_wrap:
        issues.append(
            'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_newline = _str_value(style_global, 'newline')
    md_newline = _str_value(mdformat_payload, 'end_of_line')
    if style_newline is not None and md_newline is not None and style_newline != md_newline:
        issues.append(
            'mdformat end_of_line must match .config/lint/toml/format-style.toml [global.newline]'
        )

    ordered_style = _str_value(style_markdown, 'ordered_list_style')
    md_number = _bool_value(mdformat_payload, 'number')
    if ordered_style == 'one' and md_number is not None and not md_number:
        issues.append('mdformat number must be true when markdown.ordered_list_style is "one"')


def _check_markdownlint_style_consistency(
    issues: list,
    style_markdown: dict,
    markdownlint_payload: object,
) -> None:
    """Check markdownlint rules against markdown style profile.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_markdown (dict): Markdown style settings.
        markdownlint_payload (object): Parsed markdownlint config payload.
    """
    if not isinstance(markdownlint_payload, dict):
        return

    line_rule = _rule_table(markdownlint_payload, 'MD013')
    list_indent_rule = _rule_table(markdownlint_payload, 'MD007')
    ordered_rule = _rule_table(markdownlint_payload, 'MD029')
    unordered_rule = _rule_table(markdownlint_payload, 'MD004')
    heading_rule = _rule_table(markdownlint_payload, 'MD003')
    thematic_rule = _rule_table(markdownlint_payload, 'MD035')
    em_open_rule = _rule_table(markdownlint_payload, 'MD049')
    em_close_rule = _rule_table(markdownlint_payload, 'MD050')

    style_line = _int_value(style_markdown, 'line_length')
    rule_line = _int_value(line_rule, 'line_length')
    if style_line is not None and rule_line is not None and style_line != rule_line:
        issues.append(
            'markdownlint MD013.line_length must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_indent = _int_value(style_markdown, 'list_indent')
    rule_indent = _int_value(list_indent_rule, 'indent')
    if style_indent is not None and rule_indent is not None and style_indent != rule_indent:
        issues.append(
            'markdownlint MD007.indent must match .config/lint/toml/format-style.toml [markdown.list_indent]'
        )

    _check_str_match(
        issues,
        style_markdown,
        'ordered_list_style',
        ordered_rule,
        'style',
        'markdownlint MD029.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'unordered_list_style',
        unordered_rule,
        'style',
        'markdownlint MD004.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'heading_style',
        heading_rule,
        'style',
        'markdownlint MD003.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'thematic_break',
        thematic_rule,
        'style',
        'markdownlint MD035.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_open_rule,
        'style',
        'markdownlint MD049.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_close_rule,
        'style',
        'markdownlint MD050.style',
        section='markdown',
    )


def _check_yamllint_style_consistency(
    issues: list,
    style_yaml: dict,
    yamllint_payload: object,
) -> None:
    """Check yamllint rules against yaml style profile.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_yaml (dict): YAML style settings.
        yamllint_payload (object): Parsed yamllint config payload.
    """
    if not isinstance(yamllint_payload, dict):
        return

    rules = _table(yamllint_payload, 'rules')
    line_length = _table(rules, 'line-length')
    indentation = _table(rules, 'indentation')

    _check_int_match(
        issues,
        style_yaml,
        'line_length',
        line_length,
        'max',
        'yamllint line-length.max',
    )
    _check_str_match(
        issues,
        style_yaml,
        'indent_sequences',
        indentation,
        'indent-sequences',
        'yamllint indentation.indent-sequences',
        section='yaml',
    )


def _collect_pre_commit_hooks(content: str) -> dict:
    """Return pre-commit hook payloads keyed by hook id.

    Args:
        content (str): Raw `.pre-commit-config.yaml` text.

    Returns:
        dict: Hook payloads keyed by hook id.
    """
    hooks = {}
    lines = content.splitlines()
    current_hook = None
    line_count = len(lines)
    index = 0
    while index < line_count:
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith('- id: '):
            current_hook = stripped[6:].strip()
            hooks.setdefault(current_hook, {})
            index += 1
            continue
        if current_hook is None or not stripped.startswith('args:'):
            index += 1
            continue

        payload = hooks.setdefault(current_hook, {})
        args_text = stripped[5:].strip()
        if args_text:
            payload['args'] = _parse_inline_list(args_text)
            index += 1
            continue

        args = []
        args_indent = len(line) - len(line.lstrip(' '))
        index += 1
        while index < line_count:
            next_line = lines[index]
            next_stripped = next_line.strip()
            if not next_stripped:
                index += 1
                continue
            next_indent = len(next_line) - len(next_line.lstrip(' '))
            if next_indent <= args_indent:
                break
            if next_stripped.startswith('- '):
                token = next_stripped[2:].strip().strip('"').strip("'")
                args.append(token)
                index += 1
                continue
            break
        payload['args'] = args
    return hooks


def _parse_inline_list(value: str) -> list:
    """Parse an inline YAML list value into items.

    Args:
        value (str): Raw inline YAML list token.

    Returns:
        list: Parsed inline-list items.
    """
    text = value.strip()
    if not text.startswith('[') or not text.endswith(']'):
        return []
    inner = text[1:-1].strip()
    if not inner:
        return []
    try:
        row = next(csv.reader([inner], skipinitialspace=True))
    except Exception:  # noqa: BLE001 - validation helper
        return []
    return [item.strip() for item in row if item.strip()]


def _hook_args(hooks: dict, hook_id: str) -> Optional[List[str]]:
    """Return args list for hook id.

    Args:
        hooks (dict): Hook payloads keyed by hook id.
        hook_id (str): Hook id to resolve.

    Returns:
        Optional[List[str]]: Hook args when present and valid.
    """
    payload = hooks.get(hook_id)
    if not isinstance(payload, dict):
        return None
    args = payload.get('args')
    if not isinstance(args, list):
        return None
    return [str(item) for item in args]


def _arg_has_value(args: list, flag: str, expected: str) -> bool:
    """Return whether args contain flag with expected value.

    Args:
        args (list): Hook argument list.
        flag (str): Flag to find.
        expected (str): Expected flag value.

    Returns:
        bool: True when the flag/value pair is present.
    """
    pair = '{0}={1}'.format(flag, expected)
    for idx, arg in enumerate(args):
        if arg == pair:
            return True
        if arg == flag and idx + 1 < len(args) and args[idx + 1] == expected:
            return True
    return False


def _check_pre_commit_json_style(issues: list, style_json: dict, hooks: dict) -> None:
    """Check JSON formatter args in pre-commit config.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_json (dict): JSON style settings.
        hooks (dict): Hook payloads keyed by hook id.
    """
    hook_id = 'pretty-format-json'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_pre_commit_indent_flag(issues, style_json, args, hook_id)
    sort_keys = _bool_value(style_json, 'sort_keys')
    if sort_keys is False and '--no-sort-keys' not in args:
        issues.append('pretty-format-json must disable key sorting per format-style.toml')


def _check_pre_commit_yaml_style(issues: list, style_yaml: dict, hooks: dict) -> None:
    """Check YAML formatter args in pre-commit config.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_yaml (dict): YAML style settings.
        hooks (dict): Hook payloads keyed by hook id.
    """
    hook_id = 'pretty-format-yaml'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_pre_commit_indent_flag(issues, style_yaml, args, hook_id)
    preserve_quotes = _bool_value(style_yaml, 'preserve_quotes')
    if preserve_quotes and '--preserve-quotes' not in args:
        issues.append('pretty-format-yaml must preserve quotes per format-style.toml')


def _check_pre_commit_line_endings(issues: list, style_global: dict, hooks: dict) -> None:
    """Check line-ending fixer args in pre-commit config.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_global (dict): Global style settings.
        hooks (dict): Hook payloads keyed by hook id.
    """
    args = _required_hook_args(issues, hooks, 'mixed-line-ending')
    if args is None:
        return
    newline = _str_value(style_global, 'newline')
    if newline == 'lf' and not _arg_has_value(args, '--fix', 'lf'):
        issues.append('mixed-line-ending hook must enforce LF per format-style.toml')


def _required_hook_args(issues: list, hooks: dict, hook_id: str) -> Optional[List[str]]:
    """Return hook args and report missing hook with a consistent message.

    Args:
        issues (list): Mutable issue list updated when the hook is missing.
        hooks (dict): Hook payloads keyed by hook id.
        hook_id (str): Hook id to resolve.

    Returns:
        Optional[List[str]]: Hook args when present and valid.
    """
    args = _hook_args(hooks, hook_id)
    if args is not None:
        return args
    issues.append(f'Missing pre-commit hook: {hook_id}')
    return None


def _check_pre_commit_indent_flag(
    issues: list,
    style_payload: dict,
    args: list,
    hook_id: str,
) -> None:
    """Check pre-commit formatter indent argument against style profile.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_payload (dict): Style payload holding the expected indent.
        args (list): Hook argument list.
        hook_id (str): Hook id used in diagnostics.
    """
    indent = _int_value(style_payload, 'indent')
    if indent is None or _arg_has_value(args, '--indent', str(indent)):
        return
    issues.append(f'{hook_id} indent must match .config/lint/toml/format-style.toml')


def _check_pre_commit_final_newline(issues: list, style_global: dict, hooks: dict) -> None:
    """Check final newline policy in pre-commit config.

    Args:
        issues (list): Mutable issue list updated on mismatch.
        style_global (dict): Global style settings.
        hooks (dict): Hook payloads keyed by hook id.
    """
    if _bool_value(style_global, 'final_newline') and 'end-of-file-fixer' not in hooks:
        issues.append('end-of-file-fixer hook must enforce final_newline per format-style.toml')
