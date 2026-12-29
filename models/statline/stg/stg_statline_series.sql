select table_id, topic, title, coverage, version, observation_count::bigint as observation_count, source_url, attribution, license_url
from {{ ref('raw_statline_series') }}
