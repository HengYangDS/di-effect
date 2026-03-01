# DolphinDB Script

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Capture the in-db factor logic and script submission entry point.

Resource URI: `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`

```text
def calc_daily_factor_asof(td, source_table, target_table, as_of_ts) {
    as_of = as_of_ts
    if (as_of == "") {
        as_of = td + "T16:00:00"
    }
    t = select * from loadTable("dfs://ods", source_table)
        where trade_date = td and op != `d and valid_from_ts <= as_of and valid_to_ts > as_of
    if (rows(t) == 0) {
        return table(1:0, `trade_date`symbol`ret`zscore, [STRING, STRING, DOUBLE, DOUBLE])
    }
    t = select trade_date, symbol, (close / open - 1.0) as ret from t
    stats = select avg(ret) as mu, std(ret) as sigma from t
    t = select trade_date, symbol, ret, (ret - stats.mu[0]) / stats.sigma[0] as zscore from t
    tableInsert(loadTable("dfs://factor", target_table), t)
    return t
}

def calc_daily_factor(td, source_table, target_table) {
    return calc_daily_factor_asof(td, source_table, target_table, td + "T16:00:00")
}
```

> **Note**: The Python demo ensures the target table exists before invoking the script. If you
> register a DolphinDB function view, do so with admin privileges outside the demo.

Optional function view registration (admin console):

```text
createFunctionView('calc_daily_factor')
```

You can also register the as-of variant if you need explicit overrides:

```text
createFunctionView('calc_daily_factor_asof')
```
