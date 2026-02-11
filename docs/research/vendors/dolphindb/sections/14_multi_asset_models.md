# 14 Scale and SLA: Multi-Asset Models

## 14.9 Multi-Asset Model Extensions (Recommended)

### 14.9.1 Equity and ETF

- `sym`, `exch`, `lot_size`, `sector`, `board`.
- Corporate actions and adjusted price fields managed separately.

### 14.9.2 Futures

- `contract`, `expiry`, `multiplier`, `margin_rate`.
- Main/next contract roll rules managed separately.

### 14.9.3 Options

- `underlying`, `strike`, `expiry`, `option_type`, `multiplier`.
- Vol surface and Greeks in dedicated risk tables.

### 14.9.4 FX and rates

- `ccy_pair`, `tenor`, `curve_id`.
- Curves and discount factors managed centrally.

### 14.9.5 Bonds

- `issuer`, `coupon`, `maturity`, `day_count`.
- Valuation curves and cash flow tables separated.

### 14.9.6 Example DDL snippets

Placeholders: `HASH_BUCKETS`.
Resolve hash buckets using sizing guidance in 7.1 DDL templates.

```text
// equity_ref
db = database("dfs://equity_ref", HASH, [HASH_BUCKETS])
schema = table(1:0, `sym`exch`lot_size`sector`board, [SYMBOL, SYMBOL, INT, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "equity_ref", `sym)

// futures_ref
db = database("dfs://futures_ref", HASH, [HASH_BUCKETS])
schema = table(1:0, `contract`underlying`expiry`multiplier`margin_rate, [SYMBOL, SYMBOL, DATE, DOUBLE, DOUBLE])
pt = db.createPartitionedTable(schema, "futures_ref", `contract)

// options_ref
db = database("dfs://options_ref", HASH, [HASH_BUCKETS])
schema = table(1:0, `option_id`underlying`strike`expiry`option_type`multiplier, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL, DOUBLE])
pt = db.createPartitionedTable(schema, "options_ref", `option_id)

// fx_ref
db = database("dfs://fx_ref", HASH, [HASH_BUCKETS])
schema = table(1:0, `ccy_pair`tenor`curve_id, [SYMBOL, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "fx_ref", `ccy_pair)

// bond_ref
db = database("dfs://bond_ref", HASH, [HASH_BUCKETS])
schema = table(1:0, `bond_id`issuer`coupon`maturity`day_count, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL])
pt = db.createPartitionedTable(schema, "bond_ref", `bond_id)
```
