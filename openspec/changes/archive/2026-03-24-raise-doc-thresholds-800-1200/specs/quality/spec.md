# Delta for Quality

---

## ADDED Requirements

### Requirement: Documentation Size Defaults Use the 800 or 1200 Contract

Repository documentation size governance MUST default to an 800-line soft threshold and a 1200-line hard threshold unless an explicit policy override applies.

#### Scenario: Policy loads default doc thresholds

- GIVEN the documentation size policy loads its tracked defaults
- WHEN no narrower override is configured
- THEN the soft threshold MUST resolve to 800 lines
- AND the hard threshold MUST resolve to 1200 lines

#### Scenario: Oversized docs still hit the hard cap

- GIVEN a documentation file that exceeds the hard threshold
- WHEN the doc size check runs
- THEN the check MUST still report a hard-limit violation
- AND the raised defaults do not remove the hard governance cap
