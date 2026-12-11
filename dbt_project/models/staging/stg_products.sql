with source as (
    select * from {{ source('raw', 'raw_products') }}
),

cleaned as (
    select
        cast(product_id as integer)        as product_id,
        trim(product_name)                 as product_name,
        trim(category)                     as category,
        cast(list_price as decimal(10, 2)) as list_price
    from source
)

select * from cleaned
