-- Singular test: order quantities must be positive.
-- Returns offending rows; the test passes when this query returns none.

select
    order_id,
    quantity
from {{ ref('stg_orders') }}
where quantity < 1
