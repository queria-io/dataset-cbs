select c.*, s.table_id is not null as included
from {{ ref('stg_statline_catalog') }} c
left join {{ ref('stg_statline_series') }} s using (table_id)
