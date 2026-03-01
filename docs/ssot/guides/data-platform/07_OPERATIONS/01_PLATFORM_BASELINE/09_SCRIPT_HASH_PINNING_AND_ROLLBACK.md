# Script Hash Pinning and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Ensure reproducible runs and safe rollback without code drift.

Key takeaways:

- Script hashes are pinned per release.
- Rollbacks are hash-based, not code-based.
- Adapters enforce hash integrity at runtime.

```python
from typing import List, Mapping, Optional, Tuple

from di_effect_compat.attrs import frozen
from typing_extensions import Protocol

from di_effect_data.pipeline.spec.core import PipelineSpec


@frozen(slots=True)
class AdapterContext:
    run_id: Optional[str] = None
    task_id: Optional[str] = None
    schedule_time: Optional[str] = None
    attempt: int = 1
    upstream_tasks: Tuple[str, ...] = ()


class OrchestrationAdapter(Protocol):
    def validate(self, spec: PipelineSpec, strict: bool = True) -> List[str]:
        raise NotImplementedError("OrchestrationAdapter.validate must be implemented")

    def export(
        self, spec: PipelineSpec, context: Optional[AdapterContext] = None
    ) -> Mapping[str, object]:
        raise NotImplementedError("OrchestrationAdapter.export must be implemented")
```

Rules:

- Compute hashes in `scripts-repo` CI and publish with tags.
- `pipeline-repo` references hashes in metadata and rejects mismatches.
- Rollback re-deploys prior `release.version` with pinned hashes.
- Adapters validate hashes before execution; audit logs record script hash and runtime context.
