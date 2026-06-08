# Design

No separate design notes are needed. `RUF100` through `RUF104` are Ruff-native hygiene rules that
must run with the full canonical rule set so valid suppressions for active diagnostics are preserved
and stale, redirected, invalid, or unmatched suppressions are rejected.
