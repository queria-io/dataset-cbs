select table_id, observation_id::bigint as observation_id, dimension_code, category_code, category_name
from {{ ref('raw_statline_categories') }}
