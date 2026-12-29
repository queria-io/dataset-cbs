select table_id, title, status, data_type, version, modified_at::timestamptz as modified_at,
       observation_count::bigint as observation_count, source_url
from {{ ref('raw_statline_catalog') }}
