select
    table_id, observation_id::bigint as observation_id, measure_code,
    period_code, left(period_code, 4)::integer as year,
    substr(period_code, 5, 2) as period_type, period_name, period_status,
    sex_code, sex_name, age_code, age_name, amount::double as amount, value_attribute
from {{ ref('raw_statline_observations') }}
