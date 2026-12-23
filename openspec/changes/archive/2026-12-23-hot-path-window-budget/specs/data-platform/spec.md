## ADDED Requirements

### Requirement: Hot-Path Windows Are Judged Against The Stage Budget

A hot-path window MUST be judged against the target stage budget at the 99th percentile: ingest 1.5 s, normalize 0.7 s, aggregate 2.0 s and publish 0.8 s. A latency above its stage's budget counts as over; a latency equal to it does not. A stage over budget for three consecutive windows ending at the latest window MUST name the first action of the target degradation order, and a stage within budget in a later window MUST reset its streak.

#### Scenario: a stage over its budget is reported

- GIVEN a window whose ingest latency is above 1.5 s and whose other stages are within their budgets
- WHEN the window is judged
- THEN ingest MUST be the only stage reported over budget and the total MUST be the sum of the four stages
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_stage_over_its_budget_is_reported

#### Scenario: a latency at the budget is within it

- GIVEN a window whose stage latencies equal their budgets
- WHEN the window is judged
- THEN no stage MUST be over budget and no degradation MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_latency_at_the_budget_is_within

#### Scenario: three consecutive over-budget windows name the first degradation action

- GIVEN three consecutive windows ending at the latest in which the same stage is over its budget
- WHEN the windows are judged
- THEN that stage MUST be breached and the first action of the target degradation order MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_three_consecutive_over_budget_windows_name_the_first_action

#### Scenario: a stage back within budget resets its streak

- GIVEN a stage over budget in two windows, within budget in the next, and over again in the latest
- WHEN the windows are judged
- THEN the stage MUST not be breached and no degradation MUST be named
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_a_stage_back_within_budget_resets_its_streak

#### Scenario: an invalid window is refused

- GIVEN no windows, a window missing a stage or naming another, a negative or non-numeric latency, or a threshold below one
- WHEN the windows are judged
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/quality/test_hot_path_budget.py::test_an_invalid_window_is_refused
