-- One row per order, enriched with customer and product attributes.
-- This is the conformed layer the marts are built from: the fact model
-- picks its measures from here and the dimensions project their columns.

with orders as (
    select * from {{ ref('stg_orders') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

products as (
    select * from {{ ref('stg_products') }}
),

enriched as (
    select
        o.order_id,
        o.order_date,
        o.customer_id,
        c.full_name     as customer_name,
        c.segment       as customer_segment,
        c.country       as customer_country,
        o.product_id,
        p.product_name,
        p.category      as product_category,
        o.quantity,
        o.unit_price,
        o.line_total,
        o.status,
        o.channel
    from orders o
    inner join customers c on o.customer_id = c.customer_id
    inner join products  p on o.product_id  = p.product_id
)

select * from enriched
