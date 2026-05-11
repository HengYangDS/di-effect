"""Dynamic namespace support for tests.

Responsibility: provide the single mutable attribute payload used by test doubles.
Usage: instantiate ``TestNamespace(**values)`` where a test needs an ad hoc object.
Boundary: test-only attribute storage; no production runtime or CLI semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType
from typing import Dict
from typing import Mapping

# ============================================================================
# Public API
# ============================================================================


class TestNamespace:
    """Mutable attribute namespace for test payloads."""

    __test__ = False

    def __init__(self, **values: object) -> None:
        """Populate attributes from keyword values."""
        vars(self).update(values)

    def __eq__(self, other: object) -> bool:
        """Compare namespace payloads by attribute values."""
        values = getattr(other, '__dict__', None)
        if not isinstance(values, dict):
            return NotImplemented
        return vars(self) == values

    def __repr__(self) -> str:
        """Return a compact debugging representation."""
        items = ', '.join(f'{key}={value!r}' for key, value in sorted(vars(self).items()))
        return f'{type(self).__name__}({items})'


def command_result(
    *,
    returncode: object = 0,
    stdout: object = '',
    stderr: object = '',
) -> TestNamespace:
    """Return a command-result payload for tests."""
    return TestNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def module_double(name: object, **values: object) -> ModuleType:
    """Return one fake module populated from keyword attributes."""
    module = ModuleType(str(name))
    vars(module).update(values)
    return module


def module_tree(specs: Mapping[str, Mapping[str, object]]) -> Dict[str, ModuleType]:
    """Return fake modules and attach dotted children to their parents."""
    modules = {name: module_double(name, **attrs) for name, attrs in specs.items()}
    for name, module in modules.items():
        parent_name, _, child_name = name.rpartition('.')
        parent = modules.get(parent_name)
        if parent is not None and child_name:
            setattr(parent, child_name, module)
    return modules
