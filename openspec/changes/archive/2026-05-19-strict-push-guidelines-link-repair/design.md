# Design: strict-push-guidelines-link-repair

## Gate Placement

The failed push showed that targeted strict-audit gates do not cover every full-policy publication
failure. The least split-prone fix is to reuse the canonical `policy run --mode full` command from
promotion-readiness instead of reimplementing individual full-policy checks inside autonomy code.

## Runtime Cost

The full-policy gate is intentionally heavier than earlier readiness gates. It trades a longer local
publication-readiness run for fewer remote push failures and fewer task repair loops. The gate stays
read-only from the autonomy perspective: any link repair, generated artifact sync, or policy
implementation fix remains an explicit tracked task change.
