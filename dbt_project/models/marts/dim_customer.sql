-- Customer dimension: one row per customer (type-1, current state).

with customers as (
    select * from {{ ref('stg_customers') }}
)

select
    customer_id,
    first_name,
    last_name,
    full_name,
    email,
    city,
    country,
    segment,
    signup_date
from customers
