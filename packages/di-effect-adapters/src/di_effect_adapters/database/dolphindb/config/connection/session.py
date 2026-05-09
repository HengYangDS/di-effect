"""DolphinDB `Session(...)` configuration surface.

Responsibility: Model `Session(...)` options and project them onto vendor constructor kwargs.
Usage: Import when building one DolphinDB connection profile or instantiating one session.
Boundary: Session-constructor data and projection only; no connect-call behavior or runtime creation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig

# ============================================================================
# Public API
# ============================================================================


@frozen
class DdbSessionOptions:
    """DolphinDB `Session(...)` option group."""

    keep_alive_time: Optional[int] = None
    enable_ssl: bool = False
    enable_async: bool = False
    enable_chunk_granularity_config: bool = False
    compress: bool = False
    enable_pickle: Optional[bool] = None
    protocol: Optional[object] = None
    python: bool = False
    show_output: bool = True
    sql_std: Optional[object] = None
    parser: Optional[object] = None

    def __attrs_post_init__(self) -> None:
        """Normalize `Session(...)` option fields."""
        object.__setattr__(
            self,
            'keep_alive_time',
            _normalize_optional_int(self.keep_alive_time, field='keep_alive_time'),
        )
        object.__setattr__(
            self,
            'enable_ssl',
            _normalize_bool(self.enable_ssl, field='enable_ssl'),
        )
        object.__setattr__(
            self,
            'enable_async',
            _normalize_bool(self.enable_async, field='enable_async'),
        )
        object.__setattr__(
            self,
            'enable_chunk_granularity_config',
            _normalize_bool(
                self.enable_chunk_granularity_config,
                field='enable_chunk_granularity_config',
            ),
        )
        object.__setattr__(
            self,
            'compress',
            _normalize_bool(self.compress, field='compress'),
        )
        object.__setattr__(
            self,
            'enable_pickle',
            _normalize_optional_bool(self.enable_pickle, field='enable_pickle'),
        )
        object.__setattr__(
            self,
            'protocol',
            _normalize_optional_token(self.protocol, field='protocol'),
        )
        object.__setattr__(
            self,
            'python',
            _normalize_bool(self.python, field='python'),
        )
        object.__setattr__(
            self,
            'show_output',
            _normalize_bool(self.show_output, field='show_output'),
        )
        object.__setattr__(
            self,
            'sql_std',
            _normalize_optional_token(self.sql_std, field='sql_std'),
        )
        object.__setattr__(
            self,
            'parser',
            _normalize_optional_token(self.parser, field='parser'),
        )
        _validate_protocol_selector_consistency(self)
        _validate_parser_mode(self)
        _validate_compression_protocol(self)


def session_argument_items(config: 'DdbConnectionConfig') -> Tuple[Tuple[str, object], ...]:
    """Return explicit `Session(...)` keyword arguments for one connection config."""
    session_options = config.session
    options = _enabled_toggle_items(session_options)
    if not session_options.show_output:
        options.append(('show_output', False))
    options.extend(_optional_argument_items(session_options))
    return tuple(options)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_bool(value: bool, *, field: str) -> bool:
    """Normalize a required boolean field."""
    if type(value) is not bool:
        message = f'{field} must be a bool'
        raise TypeError(message)
    return value


def _normalize_optional_bool(value: Optional[bool], *, field: str) -> Optional[bool]:
    """Normalize an optional boolean field."""
    if value is None:
        return None
    return _normalize_bool(value, field=field)


def _normalize_optional_int(value: Optional[int], *, field: str) -> Optional[int]:
    """Normalize an optional non-negative integer field."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        message = f'{field} must be a non-negative integer'
        raise ValueError(message)
    return value


def _normalize_optional_token(value: Optional[object], *, field: str) -> Optional[object]:
    """Normalize one optional token-like field while preserving non-string objects."""
    if value is None:
        return None
    if isinstance(value, str):
        return normalize_optional_str(value, field=field)
    return value


def _validate_protocol_selector_consistency(options: DdbSessionOptions) -> None:
    """Reject simultaneous use of compatibility and modern protocol selectors."""
    if options.protocol is None or options.enable_pickle is None:
        return
    message = 'protocol and enable_pickle are mutually exclusive; choose one protocol selector'
    raise ValueError(message)


def _validate_parser_mode(options: DdbSessionOptions) -> None:
    """Reject parser selections that conflict with compatibility python mode."""
    if not options.python or options.parser is None:
        return
    if _parser_selects_python(options.parser):
        return
    message = 'python=True conflicts with a non-Python parser selection'
    raise ValueError(message)


def _validate_compression_protocol(options: DdbSessionOptions) -> None:
    """Reject ambiguous or incompatible compression protocol combinations."""
    if not options.compress:
        return
    if options.protocol is not None:
        if _protocol_supports_compression(options.protocol):
            return
        message = 'compress requires protocol=PROTOCOL_DDB or PROTOCOL_DEFAULT'
        raise ValueError(message)
    if options.enable_pickle is False:
        return
    if options.enable_pickle is True:
        raise ValueError('compress is incompatible with enable_pickle=True')
    message = (
        'compress requires an explicit protocol selector: set protocol to PROTOCOL_DDB-compatible '
        'or set enable_pickle=False'
    )
    raise ValueError(message)


def _parser_selects_python(parser: object) -> bool:
    """Return whether one parser token explicitly selects Python parsing."""
    token = str(parser).strip().lower()
    return token in {
        'python',
        'parsertype.python',
    }


def _protocol_supports_compression(protocol: object) -> bool:
    """Return whether one explicit protocol token is DDB-compatible."""
    token = str(protocol).strip().lower()
    return token in {
        'protocol_default',
        'default',
        'protocol_ddb',
        'ddb',
        'keys.protocol_default',
        'keys.protocol_ddb',
    }


def _enabled_toggle_items(session_options: DdbSessionOptions) -> List[Tuple[str, object]]:
    """Return constructor boolean toggles that differ from vendor defaults."""
    toggles = (
        ('enableSSL', session_options.enable_ssl),
        ('enableASYNC', session_options.enable_async),
        ('enableChunkGranularityConfig', session_options.enable_chunk_granularity_config),
        ('compress', session_options.compress),
        ('python', session_options.python),
    )
    return [(name, True) for name, enabled in toggles if enabled]


def _optional_argument_items(session_options: DdbSessionOptions) -> List[Tuple[str, object]]:
    """Return optional constructor arguments when one explicit value is present."""
    arguments = (
        ('keepAliveTime', session_options.keep_alive_time),
        ('enablePickle', session_options.enable_pickle),
        ('protocol', session_options.protocol),
        ('sqlStd', session_options.sql_std),
        ('parser', session_options.parser),
    )
    return [(name, value) for name, value in arguments if value is not None]
