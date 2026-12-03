-- Fact: one row per service request, with keys to each dimension
-- and the measures used in Power BI.

select
    s.service_request_number,

    -- keys to dimensions
    md5(coalesce(s.request_type, '') || '|' || coalesce(s.department, '')) as request_type_key,
    s.council_district                                                     as district_key,
    s.created_at::date                                                     as created_date,

    -- timestamps
    s.created_at,
    s.closed_at,
    s.due_at,

    -- attributes
    s.status,
    s.priority,
    s.method_received,
    s.outcome,

    -- measures
    s.closed_at is null                                                    as is_open,
    round(datediff('minute', s.created_at, s.closed_at) / 1440.0, 2)       as days_to_close,
    case
        when s.due_at is null then null
        when coalesce(s.closed_at, current_timestamp()::timestamp_ntz) > s.due_at then true
        else false
    end                                                                    as is_overdue,

    s.loaded_at

from {{ ref('stg_service_requests') }} as s
