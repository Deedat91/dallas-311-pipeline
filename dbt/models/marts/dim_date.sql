-- Dimension: one row per calendar day, from the first request to today

with bounds as (

    select min(created_at)::date as start_date
    from {{ ref('stg_service_requests') }}

),

spine as (

    select
        dateadd(
            day,
            row_number() over (order by seq4()) - 1,
            (select start_date from bounds)
        ) as date_day
    from table(generator(rowcount => 5000))

)

select
    date_day,
    year(date_day)                          as year,
    quarter(date_day)                       as quarter,
    month(date_day)                         as month,
    monthname(date_day)                     as month_name,
    to_char(date_day, 'YYYY-MM')            as year_month,
    dayofweekiso(date_day)                  as day_of_week,   -- 1 = Monday
    dayname(date_day)                       as day_name,
    dayofweekiso(date_day) in (6, 7)        as is_weekend
from spine
where date_day <= current_date()
