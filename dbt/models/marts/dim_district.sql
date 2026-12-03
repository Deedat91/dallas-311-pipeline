-- Dimension: one row per city council district

select distinct
    council_district                    as district_key,
    'District ' || council_district     as district_name
from {{ ref('stg_service_requests') }}
where council_district is not null
