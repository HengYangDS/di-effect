# 02 POC and Strategy: Full-Potential Strategy (Modeling)

## DDB-02.05 Data Modeling and Partitioning

- Base fact tables use time + symbol composite partitions for pruning.
- High-frequency tick/order flows in TSDB; low-frequency wide tables in OLAP.
- Dimension and mutable state use PKEY with CDC as needed.
- Normalize time fields to avoid multi-timezone ambiguity.
