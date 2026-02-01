"""Runtime helpers shared across orchestration adapters."""

from typing import Optional
from typing import Tuple
from typing import TypeVar

from di_effect_compat.patches import field
from di_effect_compat.patches import frozen
from di_effect_core.normalize import normalize_optional_str
from di_effect_core.normalize import normalize_str_sequence
from di_effect_core.result.core import Result

E = TypeVar('E')
T = TypeVar('T')

__all__ = [
    'AdapterContext',
    'unwrap_result',
]


@frozen
class AdapterContext:
    """Runtime context passed into orchestration adapters."""

    run_id: Optional[str] = None
    task_id: Optional[str] = None
    schedule_time: Optional[str] = None
    attempt: int = 1
    upstream_tasks: Tuple[str, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'run_id', normalize_optional_str(self.run_id, field='run_id'))
        object.__setattr__(self, 'task_id', normalize_optional_str(self.task_id, field='task_id'))
        object.__setattr__(self, 'schedule_time', normalize_optional_str(self.schedule_time, field='schedule_time'))
        if not isinstance(self.attempt, int) or self.attempt < 1:
            raise ValueError('attempt must be a positive integer')
        tasks = self.upstream_tasks or ()
        object.__setattr__(
            self,
            'upstream_tasks',
            normalize_str_sequence(tasks, field='upstream_tasks'),
        )


def unwrap_result(result: Result[E, T]) -> T:
    """Return the value or raise when the Result is a Failure."""
    return result.unwrap()
