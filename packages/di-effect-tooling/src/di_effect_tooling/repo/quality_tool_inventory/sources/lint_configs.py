"""Quality inventory lint-config collector.

Responsibility: Enumerate tracked lint configuration files under the repo SSOT tree.
Usage: Call collect_lint_config_inventory from inventory/report generators.
Boundary: Filesystem reads only; no config mutation or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.quality_tool_inventory.text import object_dict
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.quality_tool_inventory.text import string_list

# ============================================================================
# Public API
# ============================================================================


def collect_lint_config_inventory(root: Path) -> dict[str, object]:
    """Collect lint configuration files under .config/lint."""
    lint_root = root / Path('.config/lint')
    files: list[str] = []
    if lint_root.exists():
        for path in sorted(lint_root.rglob('*'), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            files.append(path.relative_to(root).as_posix())
    return {'file_count': len(files), 'files': files, 'ruff': _collect_ruff_posture(root)}


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_ruff_posture(root: Path) -> dict[str, object]:
    pyproject_path = root / 'pyproject.toml'
    strict_config_path = root / '.config/lint/python/ruff-strict.toml'
    pyproject = _load_toml_file(pyproject_path)
    strict_config = _load_toml_file(strict_config_path)
    tool = object_dict(pyproject.get('tool'))
    ruff = object_dict(tool.get('ruff'))
    lint = object_dict(ruff.get('lint'))
    formatter = object_dict(ruff.get('format'))
    quote_rules = object_dict(lint.get('flake8-quotes'))
    strict_lint = object_dict(strict_config.get('lint'))

    select = string_list(lint.get('select'))
    extend_select = string_list(lint.get('extend-select'))
    ignore = string_list(lint.get('ignore'))
    strict_extend_select = string_list(strict_lint.get('extend-select'))
    per_file_ignores = _per_file_ignore_rows(object_dict(lint.get('per-file-ignores')))

    quote_style = safe_string(formatter.get('quote-style'))
    inline_quotes = safe_string(quote_rules.get('inline-quotes'))
    preview = _bool_config(lint, ruff, key='preview')
    explicit_preview_rules = _bool_config(lint, ruff, key='explicit-preview-rules')
    return {
        'config': 'pyproject.toml' if pyproject_path.exists() else '',
        'strict_config': (
            '.config/lint/python/ruff-strict.toml' if strict_config_path.exists() else ''
        ),
        'target_version': safe_string(ruff.get('target-version')),
        'line_length': ruff.get('line-length', 0),
        'preview': preview,
        'preview_enabled': 1 if preview else 0,
        'explicit_preview_rules': explicit_preview_rules,
        'explicit_preview_rules_enabled': 1 if explicit_preview_rules else 0,
        'select': select,
        'select_count': len(select),
        'extend_select': extend_select,
        'extend_select_count': len(extend_select),
        'strict_extend_select': strict_extend_select,
        'strict_extend_select_count': len(strict_extend_select),
        'ignore': ignore,
        'ignore_count': len(ignore),
        'blocking_selector_count': len({*select, *extend_select}),
        'selector_sets': _selector_set_rows(
            select=select,
            extend_select=extend_select,
            strict_extend_select=strict_extend_select,
            ignore=ignore,
        ),
        'formatter': {
            'quote_style': quote_style,
            'indent_style': safe_string(formatter.get('indent-style')),
            'line_ending': safe_string(formatter.get('line-ending')),
            'docstring_code_format': bool(formatter.get('docstring-code-format')),
            'docstring_code_line_length': safe_string(formatter.get('docstring-code-line-length')),
        },
        'quote_rule_inline_quotes': inline_quotes,
        'quote_formatter_aligned': bool(
            quote_style and inline_quotes and quote_style == inline_quotes
        ),
        'per_file_ignore_count': len(per_file_ignores),
        'per_file_ignore_rule_total': sum(_rule_count(row) for row in per_file_ignores),
        'per_file_ignores': per_file_ignores,
    }


def _load_toml_file(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    return load_toml_mapping(path, encoding='utf-8')


def _bool_config(primary: dict[str, object], fallback: dict[str, object], *, key: str) -> bool:
    return bool(primary[key]) if key in primary else bool(fallback.get(key))


def _selector_set_rows(
    *,
    select: list[str],
    extend_select: list[str],
    strict_extend_select: list[str],
    ignore: list[str],
) -> list[dict[str, object]]:
    return [
        {'name': name, 'count': len(selectors), 'selectors': selectors}
        for name, selectors in (
            ('select', select),
            ('extend-select', extend_select),
            ('strict-extend-select', strict_extend_select),
            ('ignore', ignore),
        )
    ]


def _per_file_ignore_rows(payload: dict[str, object]) -> list[dict[str, object]]:
    return [
        {'path': path, 'rule_count': len(rules), 'rules': rules}
        for path, value in sorted(
            ((safe_string(key), value) for key, value in payload.items()),
            key=lambda item: item[0],
        )
        for rules in (string_list(value),)
        if path
    ]


def _rule_count(row: dict[str, object]) -> int:
    value = row.get('rule_count')
    return value if isinstance(value, int) else 0
