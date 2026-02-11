# 11 Ops Serving and Quality: Testing and Gates

## 11.2 Automated Testing and Gates

- L1/L2/L3 validation required before production.
- Store automated load test scripts and SLA reports.
- Enforce quality gates before publish.

### 11.2.1 Release regression and metric comparison

- Compare critical query and stream latency before release.
- Run regression within the post-release window defined by policy and runbooks.
- Record deltas in change logs.
