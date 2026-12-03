{#
  Converts a text column to a timestamp.
  Tries the common formats Dallas Open Data uses; returns NULL if none match
  (instead of failing the whole model).
#}
{% macro parse_ts(column_name) %}
    coalesce(
        try_to_timestamp_ntz({{ column_name }}),
        try_to_timestamp_ntz({{ column_name }}, 'MM/DD/YYYY HH12:MI:SS AM'),
        try_to_timestamp_ntz({{ column_name }}, 'YYYY MON DD HH12:MI:SS AM')
    )
{% endmacro %}
