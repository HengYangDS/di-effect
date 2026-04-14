---
Status: stable
Date: 2026-04-14
---

# Ops Tooling: Domain Dictionary

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-12.02 Data Domain Dictionary (Example)

| Domain | Table        | Key fields     | Quality rule IDs                 |
| ------ | ------------ | -------------- | -------------------------------- |
| md     | tick         | ts, sym, price | Q-TS-001, Q-SYM-001, Q-PRICE-001 |
| trade  | trade        | ts, sym, qty   | Q-TS-001, Q-SYM-001, Q-QTY-001   |
| risk   | risk_metrics | date, var      | Q-DATE-001, Q-VAR-001            |

Notes:

- Rule ID definitions live per DDB-11.06.01 in
  [services-quality-dictionary.md](services-quality-dictionary.md).