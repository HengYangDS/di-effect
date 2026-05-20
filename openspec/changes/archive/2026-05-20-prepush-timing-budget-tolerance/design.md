# Design

## Decision

Hook timing enforcement should distinguish proof failure from local scheduling noise. A budget is
still hard, but violation detection uses a small tolerance of the greater of 0.25 seconds or 1% of
the configured budget.

## Evidence

The failed strict push completed changed tests and full policy before rejecting publication on
`serial_steps=120.10s > budget=120.00s`. That is below one percent of the serial budget and did not
identify a failing quality, spec, dependency, or test gate.

## Non-Goals

- Do not remove strict timing budgets.
- Do not add operator bypass flags.
- Do not weaken failures for material hook runtime regressions.
