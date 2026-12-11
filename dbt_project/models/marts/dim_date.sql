-- Date dimension: a daily calendar spine covering the order history
-- (2023-01-01 to 2026-12-31), with calendar attributes for reporting.
-- Written in portable SQL so it also runs on BigQuery: generate_series is
-- replaced there by GENERATE_DATE_ARRAY + UNNEST (see README).

with spine as (
    select unnest(generate_series(
        date '2023-01-01', date '2026-12-31', interval 1 day
    )) as date_day
)

select
    cast(strftime(date_day, '%Y%m%d') as integer) as date_key,
    date_day                                      as date,
    extract(year  from date_day)                  as year,
    extract(month from date_day)                  as month,
    format('{:02d}', extract(month from date_day)) as month_padded,
    strftime(date_day, '%B')                      as month_name,
    extract(day from date_day)                    as day_of_month,
    extract(dow from date_day)                    as day_of_week,
    strftime(date_day, '%A')                      as day_name,
    case when extract(dow from date_day) in (0, 6) then true else false end
                                                  as is_weekend,
    'Q' || cast(extract(quarter from date_day) as varchar) as quarter_label,
    date_trunc('month', date_day)                 as month_start_date
from spine
