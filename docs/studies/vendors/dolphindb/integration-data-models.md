---
Status: stable
Date: 2026-04-14
---

# Architecture and Models: Data Models

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-03.02 Data Model Templates and Partitioning

- Tick: `ts, sym, price, size, side, exch, seq` (TSDB; date VALUE/RANGE + sym HASH).
- Bar: `ts, sym, open, high, low, close, volume, vwap` (TSDB or OLAP; date VALUE + sym HASH).
- Order book: `ts, sym, bid_px[], bid_sz[], ask_px[], ask_sz[]` (TSDB; date + sym).
- Reference/dimension: `sym, exch, asset_class, tick_size, multiplier` (PKEY or OLAP; sym HASH).
- Factors: `ts, sym, factor_*, meta` (OLAP; date + sym).
- Positions/risk: `ts, sym, qty, cost, pnl, risk_*` (PKEY or OLAP; date + account HASH).