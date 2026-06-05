## ADDED Requirements

### Requirement: Unused-Axis Repair Candidates Respect Live Profile Usage

Repository OpenSpec routing evidence MUST distinguish dynamic facet axes that lack proposal usage
from axes that are retained by live capability profiles.

#### Scenario: profile-used axes are not unused registry candidates

- GIVEN the tracked facet registry declares one dynamic facet axis
- AND no scanned proposal history uses that axis
- AND at least one live capability profile declares that axis in `decision_axes` or
  `recommended_facets`
- WHEN routing-signal evidence derives profile repair candidates
- THEN it MUST NOT emit an unused-axis registry-retention candidate for that axis
- AND it MUST preserve that profile usage as retained topology evidence

#### Scenario: truly unused registry axes remain review candidates

- GIVEN the tracked facet registry declares one dynamic facet axis
- AND no scanned proposal history uses that axis
- AND no live capability profile declares that axis in `decision_axes` or `recommended_facets`
- WHEN routing-signal evidence derives profile repair candidates
- THEN it MUST emit an advisory registry-retention review candidate for that axis
- AND the candidate MUST remain non-mutating evidence
