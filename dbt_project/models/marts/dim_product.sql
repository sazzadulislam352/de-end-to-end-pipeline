-- Product dimension: one row per product (type-1, current state).

with products as (
    select * from {{ ref('stg_products') }}
)

select
    product_id,
    product_name,
    category,
    list_price
from products
