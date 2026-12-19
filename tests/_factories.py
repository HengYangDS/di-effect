"""Test factories for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import ast
import importlib
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from di_effect_stdlib.io.text import write_text
from tests._namespace import TestNamespace

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Mapping
    from collections.abc import MutableMapping
    from collections.abc import Sequence

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from di_effect_data.pipeline.spec.core import StepSpec
    from di_effect_data.runtime.context import AdapterContext
    from di_effect_data.runtime.context import RunContext

# ============================================================================
# Public API
# ============================================================================


def write_text_fixture(path: str | Path, content: str = "VALUE = 1\n") -> Path:
    """Write one UTF-8 fixture file and return its path."""
    target = Path(path)
    write_text(target, content, ensure_parent=True)
    return target


def capture_write_text_path(
    captured: MutableMapping[str, object],
    *,
    content_key: str = "content",
    coerce_path: bool = False,
) -> Callable[..., object]:
    """Return a write_text_path fake that records path, payload, and kwargs."""

    def _write_text_path(path: object, content: object, **kwargs: object) -> object:
        captured["path"] = Path(path) if coerce_path else path
        captured[content_key] = content
        captured["kwargs"] = kwargs
        return path

    return _write_text_path


def reload_module(name: object) -> object:
    """Reload one import target after tests mutate import-time dependencies."""
    sys.modules.pop(name, None)
    return importlib.import_module(str(name))


def is_declaration_only_module(module: ModuleType | str | Path) -> bool:
    """Return true when a module body holds only string expressions."""
    if isinstance(module, (str, Path)):
        path = Path(module)
    elif module.__file__ is None:
        raise ValueError(f"{module.__name__} has no file to inspect")
    else:
        path = Path(str(module.__file__))
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.as_posix())
    return all(
        isinstance(statement, ast.Expr)
        and isinstance(statement.value, ast.Constant)
        and isinstance(statement.value.value, str)
        for statement in tree.body
    )


def _module_name(path: Path) -> str:
    """Return the dotted module name of a source file under a ``src`` or ``tests`` tree."""
    parts = path.resolve().parts
    markers = [index for index, part in enumerate(parts) if part in ("src", "tests")]
    if markers:
        parts = parts[markers[-1] + 1 :]
    stem = parts[-1].removesuffix(".py")
    return ".".join(parts[:-1] + (() if stem == "__init__" else (stem,)))


def _attribute_chain(node: ast.expr) -> list[str] | None:
    """Return a dotted attribute chain such as ``a.b.c`` as its names, or None."""
    names: list[str] = []
    while isinstance(node, ast.Attribute):
        names.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    names.append(node.id)
    return list(reversed(names))


def _relative_module(current: str, node: ast.ImportFrom, is_package: bool) -> str:
    """Return the absolute module name of a ``from`` import."""
    if node.level == 0:
        return node.module or ""
    package = current if is_package else current.rpartition(".")[0]
    parts = package.split(".") if package else []
    if node.level > 1:
        parts = parts[: -(node.level - 1)]
    base = ".".join(parts)
    return f"{base}.{node.module}" if node.module else base


def imported_modules(path: Path, prefix: str) -> list[tuple[int, str]]:
    """Return each module a file imports by its absolute name, with its line number."""
    resolved = path.resolve()
    current = _module_name(resolved)
    is_package = resolved.name == "__init__.py"
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(resolved.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = _relative_module(current, node, is_package)
            if module:
                found.append((node.lineno, module))
            if module and module != prefix and not module.startswith(f"{prefix}."):
                found.extend(
                    (node.lineno, f"{module}.{alias.name}")
                    for alias in node.names
                    if alias.name != "*"
                )
    return found


def _called_name(
    node: ast.Call,
    imported: dict[str, tuple[str, str]],
    modules: dict[str, str],
) -> str | None:
    """Return the name a call invokes when it can be an optional-dependency probe.

    A bare name resolves through its import alias. An attribute call counts only when its
    receiver resolves through the module's imports to a project module (``di_effect_*``).
    """
    func = node.func
    if isinstance(func, ast.Name):
        return imported[func.id][1] if func.id in imported else func.id
    if isinstance(func, ast.Attribute):
        chain = _attribute_chain(func)
        if chain is None or chain[0] not in modules:
            return None
        receiver = ".".join([modules[chain[0]], *chain[1:-1]])
        return func.attr if receiver.startswith("di_effect_") else None
    return None


def registry_probe_sources(path: str | Path) -> set[str]:
    """Return the registry modules that a module's optional-dependency probes draw from.

    A probe call is a call to ``optional`` or a name ending in ``_optional_dependency``: by bare
    name resolved through its import alias, or as an attribute of an imported project module. Its
    first argument must resolve to a constant of a module whose last component is ``registry``.
    """
    file_path = Path(path)
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=file_path.as_posix())
    current = _module_name(file_path)
    imported: dict[str, tuple[str, str]] = {}
    modules: dict[str, str] = {}
    stars: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    modules[alias.asname] = alias.name
                else:
                    root = alias.name.split(".")[0]
                    modules[root] = root
        elif isinstance(node, ast.ImportFrom):
            source = _relative_module(current, node, file_path.name == "__init__.py")
            for alias in node.names:
                if alias.name == "*":
                    stars.add(source)
                    continue
                local = alias.asname or alias.name
                imported[local] = (source, alias.name)
                modules[local] = f"{source}.{alias.name}"

    sources: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _called_name(node, imported, modules)
        if name is None or not (name == "optional" or name.endswith("_optional_dependency")):
            continue
        if not node.args:
            raise ValueError(f"{file_path}: probe call {name} must pass a registry constant")
        argument = node.args[0]
        if isinstance(argument, ast.Name):
            if argument.id in imported:
                module = imported[argument.id][0]
            else:
                candidates = [star for star in stars if star.rsplit(".", 1)[-1] == "registry"]
                if len(candidates) != 1:
                    raise ValueError(
                        f"{file_path}: probe call {name}({argument.id}) does not draw from a "
                        "registry module"
                    )
                module = candidates[0]
        elif isinstance(argument, ast.Attribute):
            chain = _attribute_chain(argument)
            if chain is None or chain[0] not in modules:
                raise ValueError(
                    f"{file_path}: probe call {name} must pass a registry constant name"
                )
            module = ".".join([modules[chain[0]], *chain[1:-1]])
        else:
            raise TypeError(f"{file_path}: probe call {name} must pass a registry constant name")
        if module.rsplit(".", 1)[-1] != "registry":
            constant = ast.unparse(argument)
            raise ValueError(
                f"{file_path}: probe call {name}({constant}) does not draw from a registry module"
            )
        sources.add(module)
    return sources


def repository_root() -> Path:
    """Return the repository root for tests that inspect tracked files."""
    return Path(__file__).resolve().parents[1]


def namespace_args(**values: object) -> TestNamespace:
    """Return an ad hoc namespace for command tests."""
    return TestNamespace(**values)


def path_args(*paths: str, **values: object) -> TestNamespace:
    """Return command args with a normalized optional ``paths`` attribute."""
    payload = dict(values)
    payload.setdefault("paths", [Path(path) for path in paths] or None)
    return TestNamespace(**payload)


def argv_tail_args(*argv_tail: str, **values: object) -> TestNamespace:
    """Return command args with a normalized ``argv_tail`` attribute."""
    payload = dict(values)
    payload.setdefault("argv_tail", list(argv_tail))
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
    payload_key: str = "command_locals",
) -> Callable[..., int]:
    """Return a run_local_prepared_command fake that records payload and kwargs."""

    def _run_local_prepared_command(command_locals: object, **kwargs: object) -> int:
        payload = dict(command_locals)  # type: ignore[arg-type]
        captured_kwargs = dict(kwargs)
        if "script_path" not in captured_kwargs:
            inferred = _infer_runner_script_path(captured_kwargs.get("runner"))
            if inferred is not None:
                captured_kwargs["script_path"] = inferred
        captured[payload_key] = payload
        captured["payload"] = payload
        captured["kwargs"] = captured_kwargs
        if "runner" in captured_kwargs:
            captured["runner"] = captured_kwargs["runner"]
        return return_code

    return _run_local_prepared_command


def run_context_factory(**overrides: object) -> RunContext:
    from di_effect_data.runtime.context import RunContext

    defaults = {
        "run_id": "run_20260205_001",
        "mode": "backfill",
        "as_of": datetime(2024, 12, 31, tzinfo=UTC),
        "market": "CN-A",
        "asset_class": "equity",
        "frequency": "1d",
        "universe_id": "CSI300",
        "calendar_id": "SSE",
        "symbology_id": "INTERNAL_V1",
        "dataset_version": None,
        "session_id": None,
    }
    defaults.update(overrides)
    return RunContext(**defaults)


def adapter_context_factory(**overrides: object) -> AdapterContext:
    from di_effect_data.runtime.context import AdapterContext

    defaults = {
        "run_id": "run_20260205_001",
        "task_id": "task_001",
        "schedule_time": "2026-02-05T00:00:00Z",
        "attempt": 1,
        "upstream_tasks": (),
    }
    defaults.update(overrides)
    return AdapterContext(**defaults)


def step_spec_factory(
    *,
    name: str = "step",
    fn: Callable[..., object] | None = None,
    inputs: Sequence[str] | None = None,
    outputs: Sequence[str] | None = None,
    retries: int = 0,
    timeout_s: int | None = None,
    tags: Sequence[str] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
) -> StepSpec:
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
    name: str = "pipeline",
    steps: Sequence[StepSpec] | None = None,
    edges: Sequence[tuple[str, str]] | None = None,
    metadata: Mapping[str, object] | None = None,
    run_context: RunContext | None = None,
    schedule: str | None = None,
    mode: str = "batch",
    owner: str | None = None,
    tags: Sequence[str] | None = None,
) -> PipelineSpec:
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


def _infer_runner_script_path(runner: object) -> Path | None:
    module_name = str(getattr(runner, "__module__", "") or "").strip()
    if not module_name:
        return None
    module = sys.modules.get(module_name)
    module_file = getattr(module, "__file__", None)
    if not module_file:
        return None
    return Path(str(module_file)).resolve()


def _noop(*_args: object, **_kwargs: object) -> None:
    return None
