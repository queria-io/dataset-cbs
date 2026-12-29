select table_id, measure_code, measure_name, unit, decimals::integer as decimals, definition
from {{ ref('raw_statline_measures') }}
