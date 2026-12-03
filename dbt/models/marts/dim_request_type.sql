-- Dimension: one row per request type + department

select distinct
    md5(coalesce(request_type, '') || '|' || coalesce(department, '')) as request_type_key,
    request_type,
    department
from {{ ref('stg_service_requests') }}
