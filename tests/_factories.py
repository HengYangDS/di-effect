"""Test factories for di-effect."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Callable
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_stdlib.io.text import write_text
from tests._namespace import TestNamespace

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import PipelineSpec
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.runtime.context import AdapterContext
    from di_effect_data.runtime.context import RunContext

# ============================================================================
# Public API
# ============================================================================


def write_text_fixture(path: Union[str, Path], content: str = 'VALUE = 1\n') -> Path:
    """Write one UTF-8 fixture file and return its path."""
    target = Path(path)
    write_text(target, content, ensure_parent=True)
    return target


def capture_write_text_path(
    captured: MutableMapping[str, object],
    *,
    content_key: str = 'content',
    coerce_path: bool = False,
) -> Callable[..., object]:
    """Return a write_text_path fake that records path, payload, and kwargs."""

    def _write_text_path(path: object, content: object, **kwargs: object) -> object:
        captured['path'] = Path(path) if coerce_path else path
        captured[content_key] = content
        captured['kwargs'] = kwargs
        return path

    return _write_text_path


def reload_module(name: object) -> object:
    """Reload one import target after tests mutate import-time dependencies."""
    sys.modules.pop(name, None)
    return importlib.import_module(str(name))


def repository_root() -> Path:
    """Return the repository root for tests that inspect tracked files."""
    return Path(__file__).resolve().parents[1]


def namespace_args(**values: object) -> TestNamespace:
    """Return an ad hoc namespace for command tests."""
    return TestNamespace(**values)


def path_args(*paths: str, **values: object) -> TestNamespace:
    """Return command args with a normalized optional ``paths`` attribute."""
    payload = dict(values)
    payload.setdefault('paths', [Path(path) for path in paths] or None)
    return TestNamespace(**payload)


def argv_tail_args(*argv_tail: str, **values: object) -> TestNamespace:
    """Return command args with a normalized ``argv_tail`` attribute."""
    payload = dict(values)
    payload.setdefault('argv_tail', list(argv_tail))
    return TestNamespace(**payload)


def default_args(defaults: Mapping[str, object], **overrides: object) -> TestNamespace:
    """Return command args from defaults plus explicit overrides."""
    payload = dict(defaults)
    payload.update(overrides)
    return TestNamespace(**payload)


def capture_run_local_prepared_command(
    captured: MutableMapping[str, object],
    *,
    return_code: int = 17,
    payload_key: str = 'command_locals',
) -> Callable[..., int]:
    """Return a run_local_prepared_command fake that records payload and kwargs."""

    def _run_local_prepared_command(command_locals: object, **kwargs: object) -> int:
        payload = dict(command_locals)  # type: ignore[arg-type]
        captured_kwargs = dict(kwargs)
        if 'script_path' not in captured_kwargs:
            inferred = _infer_runner_script_path(captured_kwargs.get('runner'))
            if inferred is not None:
                captured_kwargs['script_path'] = inferred
        captured[payload_key] = payload
        captured['payload'] = payload
        captured['kwargs'] = captured_kwargs
        if 'runner' in captured_kwargs:
            captured['runner'] = captured_kwargs['runner']
        return return_code

    return _run_local_prepared_command


def _infer_runner_script_path(runner: object) -> Optional[Path]:
    module_name = str(getattr(runner, '__module__', '') or '').strip()
    if not module_name:
        return None
    module = sys.modules.get(module_name)
    module_file = getattr(module, '__file__', None)
    if not module_file:
        return None
    return Path(str(module_file)).resolve()


def run_context_factory(**overrides: object) -> 'RunContext':
    from di_effect_data.runtime.context import RunContext

    defaults = {
        'run_id': 'run_20260205_001',
        'mode': 'backfill',
        'as_of': datetime(2024, 12, 31, tzinfo=timezone.utc),
        'market': 'CN-A',
        'asset_class': 'equity',
        'frequency': '1d',
        'universe_id': 'CSI300',
        'calendar_id': 'SSE',
        'symbology_id': 'INTERNAL_V1',
        'dataset_version': None,
        'session_id': None,
    }
    defaults.update(overrides)
    return RunContext(**defaults)


def adapter_context_factory(**overrides: object) -> 'AdapterContext':
    from di_effect_data.runtime.context import AdapterContext

    defaults = {
        'run_id': 'run_20260205_001',
        'task_id': 'task_001',
        'schedule_time': '2026-02-05T00:00:00Z',
        'attempt': 1,
        'upstream_tasks': (),
    }
    defaults.update(overrides)
    return AdapterContext(**defaults)


def step_spec_factory(
    *,
    name: str = 'step',
    fn: Optional[Callable[..., object]] = None,
    inputs: Optional[Sequence[str]] = None,
    outputs: Optional[Sequence[str]] = None,
    retries: int = 0,
    timeout_s: Optional[int] = None,
    tags: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    run_context: Optional['RunContext'] = None,
) -> 'StepSpec':
    from di_effect_data.pipeline.spec.core import StepSpec

    return StepSpec(
        name=name,
        fn=fn or _noop,
        inputs=tuple(inputs or ()),
        outputs=tuple(outputs or ()),
        retries=retries,
        timeout_s=timeout_s,
        tags=tuple(tags or ()),
        metadata=metadata,
        run_context=run_context,
    )


def pipeline_spec_factory(
    *,
    name: str = 'pipeline',
    steps: Optional[Sequence['StepSpec']] = None,
    edges: Optional[Sequence[Tuple[str, str]]] = None,
    metadata: Optional[Mapping[str, object]] = None,
    run_context: Optional['RunContext'] = None,
    schedule: Optional[str] = None,
    mode: str = 'batch',
    owner: Optional[str] = None,
    tags: Optional[Sequence[str]] = None,
) -> 'PipelineSpec':
    from di_effect_data.pipeline.spec.core import PipelineSpec

    if steps is None:
        steps = (step_spec_factory(),)
    return PipelineSpec(
        name=name,
        steps=tuple(steps),
        edges=tuple(edges or ()),
        metadata=metadata,
        run_context=run_context,
        schedule=schedule,
        mode=mode,
        owner=owner,
        tags=tuple(tags or ()),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _noop(*_args: object, **_kwargs: object) -> None:
    return None
