"""Extended tests for serde helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime
import decimal
import enum
import json
import pathlib
import sys
import types
import uuid

import pytest

import di_effect_compat.attrs as attrs
import di_effect_core.serde.core as serde
from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.hooks.core import hookimpl
from di_effect_core.serde.core import SafeJSONEncoder
from di_effect_core.serde.core import safe_encode
from di_effect_core.serde.core import serialize_exception
from di_effect_core.serde.hooks import safe_encode_with_hooks

# ============================================================================
# Helpers
# ============================================================================


@attrs.define
class Point:
    x: int
    y: int


class Color(enum.Enum):
    RED = 'red'


class ShapeThing:
    def __init__(self, shape):
        self.shape = shape


class BrokenRepr:
    def __repr__(self):
        raise RuntimeError('boom')


class ErrorShape:
    @property
    def shape(self):
        raise ValueError('bad shape')


class HookPlugin:
    @hookimpl
    def encode(self, obj, obj_type):
        if isinstance(obj, Point):
            return {'hooked': True, 'x': obj.x, 'y': obj.y}
        return None


class StructuredError(Exception):
    def __init__(self, message, *, code, context):
        super().__init__(message)
        self.message = message
        self.code = code
        self.context = context
        self.timestamp = datetime.datetime.now(datetime.timezone.utc)
        self.metadata = {'source': 'test'}
        self.fingerprint = 'structured'


def _build_fake_numpy_module():
    """Build fake numpy module."""
    numpy_mod = types.ModuleType('numpy')

    class ndarray:
        def __init__(self):
            self.shape = (2, 3)
            self.dtype = 'int32'

    class integer:
        def item(self):
            return 7

    numpy_mod.ndarray = ndarray
    numpy_mod.integer = integer
    numpy_mod.floating = integer
    numpy_mod.bool_ = integer
    numpy_mod.complexfloating = integer
    return numpy_mod, ndarray, integer


def _build_fake_pandas_module():
    """Build fake pandas module."""
    pandas_mod = types.ModuleType('pandas')

    class DataFrame:
        def __init__(self):
            self.shape = (4, 2)

    class Series:
        def __init__(self):
            self.shape = (4,)
            self.name = 's'

    class Timestamp:
        def isoformat(self):
            return '2025-01-01T00:00:00+00:00'

    class Period:
        def __str__(self):
            return '2025Q1'

    pandas_mod.DataFrame = DataFrame
    pandas_mod.Series = Series
    pandas_mod.Timestamp = Timestamp
    pandas_mod.Period = Period
    return pandas_mod, DataFrame, Series, Timestamp, Period


def _build_fake_xarray_module():
    """Build fake xarray module."""
    xarray_mod = types.ModuleType('xarray')

    class DataArray:
        def __init__(self):
            self.name = 'da'
            self.dims = ('x',)
            self.shape = (2,)

    class Dataset:
        def __init__(self):
            self.dims = {'x': 2}

    xarray_mod.DataArray = DataArray
    xarray_mod.Dataset = Dataset
    return xarray_mod, DataArray, Dataset


def _reset_external_lib_types() -> None:
    """Reset external lib types."""
    serde._EXTERNAL_LIB_TYPES['numpy'].clear()
    serde._EXTERNAL_LIB_TYPES['pandas'].clear()
    serde._EXTERNAL_LIB_TYPES['xarray'].clear()


def _assert_external_lib_encodings(
    ndarray_cls,
    integer_cls,
    dataframe_cls,
    series_cls,
    timestamp_cls,
    period_cls,
    data_array_cls,
    dataset_cls,
) -> None:
    """Return assert external lib encodings."""
    _reset_external_lib_types()
    assert safe_encode(ndarray_cls()).startswith('np.ndarray(')
    assert safe_encode(integer_cls()) == 7
    assert safe_encode(dataframe_cls()).startswith('pd.DataFrame')
    assert safe_encode(series_cls()).startswith('pd.Series')
    assert safe_encode(timestamp_cls()) == '2025-01-01T00:00:00+00:00'
    assert safe_encode(period_cls()) == '2025Q1'
    assert safe_encode(data_array_cls()).startswith('xr.DataArray')
    assert safe_encode(dataset_cls()).startswith('xr.Dataset')


def _assert_bad_scalar(numpy_mod) -> None:
    """Return assert bad scalar."""

    class BadScalar:
        def item(self):
            raise ValueError('boom')

    numpy_mod.integer = BadScalar
    numpy_mod.floating = BadScalar
    numpy_mod.bool_ = BadScalar
    numpy_mod.complexfloating = BadScalar
    serde._EXTERNAL_LIB_TYPES['numpy'].clear()
    assert safe_encode(BadScalar()) is not None


def _assert_bad_dataframe(pandas_mod) -> None:
    """Return assert bad dataframe."""

    class BadDataFrame:
        def __init__(self):
            self.shape = (1, 1)

    pandas_mod.DataFrame = BadDataFrame
    serde._EXTERNAL_LIB_TYPES['pandas'].clear()
    assert safe_encode(BadDataFrame()).startswith('pd.DataFrame')


# ============================================================================
# Tests
# ============================================================================


def test_safe_encode_primitives_and_collections():
    assert safe_encode(1) == 1
    assert safe_encode('ok') == 'ok'

    data = {'a': [1, 2]}
    assert safe_encode(data)['a'] == [1, 2]

    loop = []
    loop.append(loop)
    encoded = safe_encode(loop)
    assert isinstance(encoded[0], str)
    assert 'CycleDetected' in encoded[0]

    truncated = safe_encode(list(range(5)), _max_collection_size=2)
    assert truncated[-1].startswith('... (truncated,')


def test_safe_encode_depth_guard():
    nested: list = []
    cursor = nested
    for _ in range(DEFAULT_MAX_RECURSION_DEPTH + 2):
        next_level: list = []
        cursor.append(next_level)
        cursor = next_level

    encoded = safe_encode(nested)
    cursor = encoded
    for _ in range(DEFAULT_MAX_RECURSION_DEPTH + 2):
        if not isinstance(cursor, list) or not cursor:
            break
        cursor = cursor[0]

    assert isinstance(cursor, str)
    assert cursor.startswith('<MaxDepthExceeded:')


def test_safe_encode_attrs_enum_bytes_temporal_misc():
    point = Point(3, 4)
    assert safe_encode(point) == {'x': 3, 'y': 4}

    assert safe_encode(Color.RED) == 'red'

    assert safe_encode(b'hello') == 'hello'
    assert safe_encode(b'\xff') == 'ff'

    assert safe_encode(datetime.date(2025, 1, 1)) == '2025-01-01'
    assert safe_encode(datetime.time(1, 2, 3)) == '01:02:03'
    assert safe_encode(datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc)).startswith(
        '2025-01-01'
    )

    assert safe_encode(decimal.Decimal('1.5')) == '1.5'
    assert safe_encode(uuid.UUID(int=0)) == str(uuid.UUID(int=0))
    assert safe_encode(pathlib.Path('a/b')) == str(pathlib.Path('a/b'))


def test_safe_encode_hook_override():
    hooks = get_global_hooks()
    plugin = HookPlugin()
    hooks.register(plugin)
    try:
        payload = safe_encode_with_hooks(Point(1, 2))
        assert payload['hooked'] is True
    finally:
        hooks.unregister(plugin)


def test_safe_encode_hook_returns_none():
    hooks = get_global_hooks()

    class Token:
        def __repr__(self):
            return 'token'

    class Plugin:
        @hookimpl
        def encode(self, obj, obj_type):
            if isinstance(obj, Token):
                return
            return

    plugin = Plugin()
    hooks.register(plugin)
    try:
        instance = Token()
        assert safe_encode_with_hooks(instance) == repr(instance)
    finally:
        hooks.unregister(plugin)


def test_serialize_exception_chain_and_traceback():
    inner = ValueError('inner')
    outer = StructuredError('outer', code='E', context={'value': 1})
    try:
        raise outer
    except StructuredError as exc:
        exc.__cause__ = inner
        result = serialize_exception(exc, include_traceback=True)
    assert result['type'] == 'StructuredError'
    assert result['context']['value'] == 1
    assert result['cause']['type'] == 'ValueError'
    assert 'traceback' in result


def test_safe_encode_shapeable_and_repr_fallback():
    shaped = ShapeThing((2, 3))
    assert safe_encode(shaped).startswith('ShapeThing(')

    broken = BrokenRepr()
    encoded = safe_encode(broken)
    assert encoded.startswith('<Unrepresentable')

    error_shape = ErrorShape()
    encoded_error_shape = safe_encode(error_shape)
    assert encoded_error_shape == repr(error_shape)


def test_safe_encode_shapeable_nominal_error_path(monkeypatch):
    import abc

    class AlwaysShapeMeta(abc.ABCMeta):
        def __instancecheck__(cls, _instance):
            return True

    class AlwaysShapeable(metaclass=AlwaysShapeMeta):
        pass

    monkeypatch.setattr(serde, 'Shapeable', AlwaysShapeable)

    hit = {'count': 0}

    class NominalShape:
        @property
        def shape(self):
            hit['count'] += 1
            raise ValueError('bad shape')

    instance = NominalShape()
    assert serde._encode_external(instance) == repr(instance)
    assert hit['count'] == 1


def test_safe_encode_custom_encoder_error_and_attrs_fallback():
    @attrs.define
    class Record:
        value: int

    def bad_encoder(_obj):
        raise TypeError('boom')

    original = serde._CUSTOM_ENCODERS.get(object)
    try:
        serde._CUSTOM_ENCODERS[object] = bad_encoder
        serde._RESOLVED_ENCODERS_CACHE.clear()
        instance = Record(1)
        assert safe_encode(instance) == {'value': 1}
    finally:
        if original is None:
            serde._CUSTOM_ENCODERS.pop(object, None)
        else:
            serde._CUSTOM_ENCODERS[object] = original
        serde._RESOLVED_ENCODERS_CACHE.clear()


def test_safe_encode_attrs_asdict_error(monkeypatch):
    @attrs.define
    class Record:
        value: int

    instance = Record(1)

    def bad_asdict(*_args, **_kwargs):
        raise TypeError('boom')

    monkeypatch.setattr(serde.attrs, 'asdict', bad_asdict)
    assert safe_encode(instance) == repr(instance)


def test_safe_encode_external_libs_with_fake_modules():
    orig = {name: sys.modules.get(name) for name in ('numpy', 'pandas', 'xarray')}

    numpy_mod, ndarray_cls, integer_cls = _build_fake_numpy_module()
    pandas_mod, dataframe_cls, series_cls, timestamp_cls, period_cls = _build_fake_pandas_module()
    xarray_mod, data_array_cls, dataset_cls = _build_fake_xarray_module()

    sys.modules['numpy'] = numpy_mod
    sys.modules['pandas'] = pandas_mod
    sys.modules['xarray'] = xarray_mod

    try:
        _assert_external_lib_encodings(
            ndarray_cls,
            integer_cls,
            dataframe_cls,
            series_cls,
            timestamp_cls,
            period_cls,
            data_array_cls,
            dataset_cls,
        )
        _assert_bad_scalar(numpy_mod)
        _assert_bad_dataframe(pandas_mod)
    finally:
        for name, module in orig.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def test_try_encode_pandas_timestamp_branch():
    pandas_mod = types.ModuleType('pandas')

    class DataFrame:
        pass

    class Series:
        pass

    hit = {'count': 0}

    class Timestamp:
        def isoformat(self):
            hit['count'] += 1
            return '2025-01-01T00:00:00+00:00'

    class TimestampNoIsoformat:
        def __str__(self):
            return 'no-isoformat'

    class Period:
        def __str__(self):
            return '2025Q1'

    pandas_mod.DataFrame = DataFrame
    pandas_mod.Series = Series
    pandas_mod.Timestamp = Timestamp
    pandas_mod.Period = Period

    serde._EXTERNAL_LIB_TYPES['pandas'].clear()
    assert serde._try_encode_pandas(Timestamp(), pandas_mod) == '2025-01-01T00:00:00+00:00'
    assert hit['count'] == 1

    pandas_mod.Timestamp = TimestampNoIsoformat
    serde._EXTERNAL_LIB_TYPES['pandas'].clear()
    assert serde._try_encode_pandas(TimestampNoIsoformat(), pandas_mod) == 'no-isoformat'


def test_safe_encode_dict_truncation_and_bad_len():
    payload = safe_encode({'a': 1, 'b': 2}, _max_collection_size=1)
    assert list(payload.keys()) == ['a']

    class BadLen(list):
        def __len__(self):
            raise TypeError('boom')

    data = BadLen([1, 2, 3])
    encoded = safe_encode(data, _max_collection_size=1)
    assert encoded[-1].endswith('unknown items total)')


def test_safe_getattr_and_encoder_cache_paths():
    class BadAttr:
        def __getattr__(self, _name):
            raise TypeError('boom')

    assert serde._safe_getattr(BadAttr(), 'x', fallback=1) == 1

    serde._RESOLVED_ENCODERS_CACHE.clear()
    serde._CUSTOM_ENCODERS['bad'] = lambda _obj: _obj
    try:
        assert serde._get_encoder(int) is None
        assert serde._get_encoder(int) is None
    finally:
        serde._CUSTOM_ENCODERS.pop('bad', None)
        serde._RESOLVED_ENCODERS_CACHE.clear()


def test_get_encoder_cache_inside_lock():
    class Cache(dict):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def __contains__(self, key):
            self.calls += 1
            if self.calls == 1:
                return False
            return dict.__contains__(self, key)

    cache = Cache()
    cache[str] = None
    original_cache = serde._RESOLVED_ENCODERS_CACHE
    try:
        serde._RESOLVED_ENCODERS_CACHE = cache
        assert serde._get_encoder(str) is None
    finally:
        serde._RESOLVED_ENCODERS_CACHE = original_cache


def test_encode_external_encoder_errors_and_unknown_type():
    dummy = types.ModuleType('dummy')
    sys.modules['dummy'] = dummy
    original = serde._EXTERNAL_ENCODERS.get('dummy')
    try:
        serde._EXTERNAL_ENCODERS['dummy'] = lambda _obj, _lib: (_ for _ in ()).throw(
            TypeError('boom')
        )
        instance = object()
        assert serde._encode_external(instance) == repr(instance)
    finally:
        if original is None:
            serde._EXTERNAL_ENCODERS.pop('dummy', None)
        else:
            serde._EXTERNAL_ENCODERS['dummy'] = original
        sys.modules.pop('dummy', None)

    class BadMeta(type):
        def __getattribute__(cls, name):
            if name == '__name__':
                raise AttributeError('boom')
            return super().__getattribute__(name)

    class BadObj(metaclass=BadMeta):
        def __repr__(self):
            raise RuntimeError('boom')

    encoded = serde._encode_external(BadObj())
    assert encoded.startswith('<Unrepresentable UnknownType')


def test_safe_json_encoder_uses_safe_encode():
    data = {'point': Point(5, 6)}
    payload = json.dumps(data, cls=SafeJSONEncoder)
    assert '"x": 5' in payload


def test_safe_encode_registry_and_cache_paths():
    class Custom:
        pass

    called = {'count': 0}

    @serde.safe_encode.register(Custom)
    def _encode_custom(_obj, _seen=None, _max_collection_size=None, _depth=0):
        called['count'] += 1
        return {'custom': True}

    serde._RESOLVED_ENCODERS_CACHE.clear()
    instance = Custom()
    assert safe_encode(instance) == {'custom': True}
    assert safe_encode(instance) == {'custom': True}
    assert called['count'] >= 1

    original = serde._CUSTOM_ENCODERS.get(type(None))
    try:
        serde._CUSTOM_ENCODERS[type(None)] = lambda _obj: (_ for _ in ()).throw(ValueError('boom'))

        class CustomNone:
            pass

        instance = CustomNone()
        assert safe_encode(instance) == repr(instance)
    finally:
        if original is None:
            serde._CUSTOM_ENCODERS.pop(type(None), None)
        else:
            serde._CUSTOM_ENCODERS[type(None)] = original
        serde._RESOLVED_ENCODERS_CACHE.clear()


def test_serialize_exception_cycle_and_context():
    class ContextError(Exception):
        def __init__(self, message):
            super().__init__(message)
            self.context = {'token': 'secret'}
            self.message = message
            self.code = 'E1'
            self.timestamp = datetime.datetime.now(datetime.timezone.utc)
            self.metadata = {'meta': True}
            self.fingerprint = 'ctx'

    err = ContextError('boom')
    err.__cause__ = err
    result = serialize_exception(err, include_traceback=False, exclude_keys={'token'})
    assert result['type'] == 'ContextError'
    assert 'token' not in result['context']
    assert 'cause' not in result

    cycle = serialize_exception(err, seen={id(err)})
    assert cycle['type'] == 'CycleDetected'

    class ContextOnlyError(Exception):
        def __init__(self, message):
            super().__init__(message)
            self.context = {'value': 2}
            self.code = 'E2'

    ctx_err = ContextOnlyError('ctx')
    ctx_err.__cause__ = ValueError('inner')
    ctx_result = serialize_exception(ctx_err, max_depth=0)
    assert ctx_result['context']['value'] == 2
    assert 'cause' not in ctx_result


def test_safe_json_encoder_fallback_to_default():
    class BadDefault:
        def __repr__(self):
            return '<BadDefault>'

    class BadEncoder:
        def __repr__(self):
            raise RuntimeError('boom')

    class BadJSONEncoder(SafeJSONEncoder):
        def default(self, o):
            raise RuntimeError('boom')

    payload = json.dumps({'bad': BadDefault()}, cls=SafeJSONEncoder)
    assert '<BadDefault>' in payload

    payload = json.dumps({'bad': BadEncoder()}, cls=SafeJSONEncoder)
    assert payload

    with pytest.raises(RuntimeError):
        BadJSONEncoder().default(BadDefault())


def test_safe_json_encoder_safe_encode_failure(monkeypatch):
    def boom(_obj):
        raise RuntimeError('boom')

    monkeypatch.setattr(serde, 'safe_encode', boom)
    with pytest.raises(TypeError):
        json.dumps({'bad': object()}, cls=SafeJSONEncoder)
