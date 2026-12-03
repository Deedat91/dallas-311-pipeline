-- Staging: clean names, convert types, remove duplicates.
-- One row per service request.

with source as (

    select * from {{ source('raw', 'service_requests') }}

),

renamed as (

    select
        -- identifiers
        trim(service_request_number)                                as service_request_number,

        -- descriptive fields
        trim(service_request_type)                                  as request_type,
        trim(department)                                            as department,
        try_to_number(regexp_substr(city_council_district, '\\d+')) as council_district,
        trim(address)                                               as address,
        trim(lat_location)                                          as lat_location,
        trim(status)                                                as status,
        trim(outcome)                                               as outcome,
        trim(priority)                                              as priority,
        trim(method_received_description)                           as method_received,
        trim(ert_estimated_response_time)                           as estimated_response_time,

        -- dates (text -> timestamp)
        {{ parse_ts('created_date') }}                              as created_at,
        {{ parse_ts('update_date') }}                               as updated_at,
        {{ parse_ts('closed_date') }}                               as closed_at,
        {{ parse_ts('overall_service_request_due_date') }}          as due_at,

        -- audit
        {{ parse_ts('_loaded_at') }}                                as loaded_at

    from source
    where service_request_number is not null

)

select *
from renamed
-- keep only the most recently updated version of each request
qualify row_number() over (
    partition by service_request_number
    order by updated_at desc nulls last
) = 1
