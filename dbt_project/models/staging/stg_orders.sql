with source as (
    select * from {{ source('raw', 'raw_orders') }}
),

cleaned as (
    select
        cast(order_id as integer)        as order_id,
        cast(customer_id as integer)     as customer_id,
        cast(product_id as integer)      as product_id,
        cast(order_date as date)         as order_date,
        cast(quantity as integer)        as quantity,
        cast(unit_price as decimal(10, 2)) as unit_price,
        lower(trim(status))              as status,
        lower(trim(channel))             as channel,
        cast(quantity as decimal(12, 2)) * cast(unit_price as decimal(10, 2))
                                         as line_total
    from source
)

select * from cleaned
