select o.*, m.measure_name, m.unit
from {{ ref('stg_statline_observations') }} o
left join {{ ref('stg_statline_measures') }} m using (table_id, measure_code)
