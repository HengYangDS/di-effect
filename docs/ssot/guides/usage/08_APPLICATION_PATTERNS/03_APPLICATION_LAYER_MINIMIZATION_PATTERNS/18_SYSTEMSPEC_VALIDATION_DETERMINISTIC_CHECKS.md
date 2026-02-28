# 11.18 SystemSpec Validation - Deterministic Checks

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-SPEC-VALID-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.18

```python
from typing import List
from di_effect_compat.attrs import frozen


@frozen
class SpecIssue:
    code: str
    message: str


def filter_issues(issues: List[SpecIssue], allow_codes: List[str]) -> List[SpecIssue]:
    return [issue for issue in issues if issue.code in allow_codes]


def format_issues(issues: List[SpecIssue]) -> List[str]:
    return [f"{issue.code}:{issue.message}" for issue in issues]


issues = [SpecIssue("duplicate_provider", "db at 0")]
filtered = filter_issues(issues, ["duplicate_provider"])
messages = format_issues(filtered)
```
