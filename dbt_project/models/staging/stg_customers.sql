with source as (
    select * from {{ source('raw', 'raw_customers') }}
),

cleaned as (
    select
        cast(customer_id as integer) as customer_id,
        trim(first_name)             as first_name,
        trim(last_name)              as last_name,
        trim(first_name) || ' ' || trim(last_name) as full_name,
        lower(trim(email))           as email,
        trim(city)                   as city,
        upper(trim(country))         as country,
        lower(trim(segment))         as segment,
        cast(signup_date as date)    as signup_date
    from source
)

select * from cleaned
