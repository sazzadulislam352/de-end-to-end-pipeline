-- Fact table: one row per order line, at the grain of the order.
-- Foreign keys point at dim_customer, dim_product and dim_date.

with enriched as (
    select * from {{ ref('int_orders_enriched') }}
)

select
    order_id,
    cast(strftime(order_date, '%Y%m%d') as integer) as date_key,
    customer_id,
    product_id,
    status,
    channel,
    quantity,
    unit_price,
    line_total
from enriched
