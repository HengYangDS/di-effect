"""Compact CLI argument parsing.

Responsibility: parse small flag/value/positional command surfaces without per-command loops.
Usage: import in check CLIs that do not need Typer but still need governed argument handling.
Boundary: token classification only; no report emission, root resolution, or check execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.cli.runtime_support.parsing.compact import CompactCliArgs
from di_effect_tooling.cli.runtime_support.parsing.compact import CompactCliArgsWithIntegerOptions
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_HELP_OPTIONS = frozenset({'-h', '--help'})
_CHANGED_SCOPE_FLAG_OPTIONS = {'--changed-only': ('changed_only', True)}
_CHANGED_SCOPE_VALUE_OPTIONS = {'--base': 'base', '--head': 'head'}

# ============================================================================
# Public API
# ============================================================================


def parse_compact_cli_args(
    tokens: Sequence[str],
    *,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    append_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    allow_positionals: bool = False,
    missing_value_message: str = 'missing value for option: {option}',
    unsupported_option_message: str = 'unsupported option: {option}',
    unexpected_argument_message: str = 'unexpected argument: {argument}',
) -> CompactCliArgs:
    """Parse one compact CLI token stream into values, positionals, help, or error."""
    values: Dict[str, object] = dict(defaults or {})
    positionals = []
    flags = dict(flag_options or {})
    options = dict(value_options or {})
    append_options = dict(append_value_options or {})
    index = 0
    while index < len(tokens):
        token = str(tokens[index])
        if token in _HELP_OPTIONS:
            return CompactCliArgs(values=values, positionals=positionals, help_requested=True)
        flag = flags.get(token)
        if flag is not None:
            key, value = flag
            values[key] = value
            index += 1
            continue
        append_key = append_options.get(token)
        if append_key is not None:
            if index + 1 >= len(tokens):
                return _parse_error(
                    values,
                    positionals,
                    missing_value_message.format(option=token),
                )
            values[append_key] = (*_value_sequence(values.get(append_key)), str(tokens[index + 1]))
            index += 2
            continue
        value_key = options.get(token)
        if value_key is not None:
            if index + 1 >= len(tokens):
                return _parse_error(
                    values,
                    positionals,
                    missing_value_message.format(option=token),
                )
            values[value_key] = str(tokens[index + 1])
            index += 2
            continue
        if token.startswith('-'):
            return _parse_error(
                values,
                positionals,
                unsupported_option_message.format(option=token),
            )
        if not allow_positionals:
            return _parse_error(
                values,
                positionals,
                unexpected_argument_message.format(argument=token),
            )
        positionals.append(token)
        index += 1
    return CompactCliArgs(values=values, positionals=positionals)


def parse_changed_scope_cli_args(
    tokens: Sequence[str],
    *,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    append_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    allow_positionals: bool = True,
    missing_value_message: str = 'missing value for option: {option}',
    unsupported_option_message: str = 'unsupported option: {option}',
    unexpected_argument_message: str = 'unexpected argument: {argument}',
) -> ChangedScopeCliArgs:
    """Parse the standard changed-scope CLI shape plus optional command-owned options."""
    flags: Dict[str, Tuple[str, object]] = dict(_CHANGED_SCOPE_FLAG_OPTIONS)
    flags.update(flag_options or {})
    values: Dict[str, str] = dict(_CHANGED_SCOPE_VALUE_OPTIONS)
    values.update(value_options or {})
    parsed = parse_compact_cli_args(
        tokens,
        flag_options=flags,
        value_options=values,
        append_value_options=append_value_options,
        defaults={
            'base': None,
            'changed_only': False,
            'head': None,
            **dict(defaults or {}),
        },
        allow_positionals=allow_positionals,
        missing_value_message=missing_value_message,
        unsupported_option_message=unsupported_option_message,
        unexpected_argument_message=unexpected_argument_message,
    )
    return ChangedScopeCliArgs(
        values=parsed.values,
        changed_only=bool(parsed.values.get('changed_only', False)),
        base=_optional_str(parsed.values.get('base')),
        head=_optional_str(parsed.values.get('head')),
        paths=parsed.positionals,
        help_requested=parsed.help_requested,
        error=parsed.error,
    )


def parse_compact_cli_args_with_integer_options(
    tokens: Sequence[str],
    *,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    integer_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    allow_positionals: bool = False,
) -> Union[str, CompactCliArgsWithIntegerOptions]:
    """Parse compact args and normalize configured integer value options."""
    parsed = parse_compact_cli_args(
        tokens,
        flag_options=flag_options,
        value_options=value_options,
        defaults=defaults,
        allow_positionals=allow_positionals,
    )
    if parsed.error is not None:
        return parsed.error
    parsed_ints = parse_integer_option_values(
        parsed.values,
        integer_value_options or value_options or {},
    )
    if isinstance(parsed_ints, str):
        return parsed_ints
    return CompactCliArgsWithIntegerOptions(
        values=parsed.values,
        integer_values=parsed_ints,
        positionals=parsed.positionals,
    )


def parse_integer_option_values(
    values: Mapping[str, object],
    option_destinations: Mapping[str, str],
) -> Union[str, Dict[str, int]]:
    """Parse integer CLI option values keyed by option spelling and value destination."""
    parsed: Dict[str, int] = {}
    for option, destination in option_destinations.items():
        if destination not in values or values[destination] is None:
            continue
        raw = str(values[destination]).strip()
        try:
            parsed[destination] = int(raw)
        except ValueError:
            return f'{option} must be an integer: {raw}'
    return parsed


def compact_namespace_parser(
    *,
    flag_options: Optional[Mapping[str, Tuple[str, object]]] = None,
    value_options: Optional[Mapping[str, str]] = None,
    append_value_options: Optional[Mapping[str, str]] = None,
    defaults: Optional[Mapping[str, object]] = None,
    allow_positionals: bool = False,
    positional_name: Optional[str] = None,
    value_converters: Optional[Mapping[str, Callable[[object], object]]] = None,
) -> Callable[[Sequence[str]], object]:
    """Build a compact parser that projects values into ``RuntimeNamespace``."""

    def parse_tokens(tokens: Sequence[str]) -> object:
        parsed = parse_compact_cli_args(
            tokens,
            flag_options=flag_options,
            value_options=value_options,
            append_value_options=append_value_options,
            defaults=defaults,
            allow_positionals=allow_positionals,
        )
        if parsed.error is not None:
            return parsed.error
        values = dict(parsed.values)
        if positional_name is not None:
            values[positional_name] = tuple(parsed.positionals)
        for name, converter in (value_converters or {}).items():
            if values.get(name) is not None:
                try:
                    values[name] = converter(values[name])
                except (TypeError, ValueError) as exc:
                    return str(exc)
        return RuntimeNamespace(**values)

    return parse_tokens


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_error(
    values: Dict[str, object],
    positionals: Sequence[str],
    error: str,
) -> CompactCliArgs:
    return CompactCliArgs(values=values, positionals=positionals, error=error)


def _optional_str(value: object) -> Optional[str]:
    if value is None:
        return None
    return str(value)


def _value_sequence(value: object) -> Tuple[object, ...]:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    return (value,)
