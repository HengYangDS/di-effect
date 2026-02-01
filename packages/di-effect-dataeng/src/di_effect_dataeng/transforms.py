"""Transform helpers for data engineering flows."""

from typing import Any
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Tuple

from di_effect_compat.patches import field
from di_effect_compat.patches import frozen
from di_effect_core.normalize import normalize_non_empty_str


@frozen
class TransformStep:
    """Single transformation step."""

    name: str
    transform: Callable[[Any], Any]
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))

    def apply(self, data: Any) -> Any:
        return self.transform(data)


@frozen
class TransformResult:
    """Result of running a single transform step."""

    name: str
    data: Any
    metadata: Mapping[str, Any] = field(factory=dict)


@frozen
class TransformReport:
    """Aggregated transform results."""

    output: Any
    steps: Tuple[TransformResult, ...] = field(factory=tuple)


def run_transforms(data: Any, steps: Iterable[TransformStep]) -> TransformReport:
    """Run all transforms in order and capture step outputs."""
    current = data
    results = []
    for step in steps:
        current = step.apply(current)
        results.append(TransformResult(step.name, current, dict(step.metadata)))
    return TransformReport(current, tuple(results))


__all__ = [
    'TransformReport',
    'TransformStep',
    'run_transforms',
]
