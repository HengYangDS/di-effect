# 12 Ops Tooling: Domain Dictionary

## 12.2 Data Domain Dictionary (Example)

| Domain | Table | Key fields | Quality rules |
| --- | --- | --- | --- |
| md | tick | ts, sym, price | ts not null, price >= 0 |
| trade | trade | ts, sym, qty | qty > 0 |
| risk | risk_metrics | date, var | var not null |
