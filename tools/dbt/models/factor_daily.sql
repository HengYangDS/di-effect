with source as (
    select
        trade_date,
        symbol,
        open,
        close,
        volume
    from {{ ref('a_share_daily') }}
),
features as (
    select
        trade_date,
        symbol,
        close / nullif(open, 0) - 1.0 as ret,
        volume
    from source
)
select * from features
