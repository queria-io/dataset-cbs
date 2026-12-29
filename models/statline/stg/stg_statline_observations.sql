select
    o.table_id, observation_id::bigint as observation_id, measure_code, period_code,
    case
        when regexp_matches(period_code, '^[0-9]{4}') then left(period_code, 4)::integer
        when period_code is null and regexp_full_match(s.coverage, '[0-9]{4}') then s.coverage::integer
    end as year,
    nullif(substr(period_code, 5, 2), '') as period_type, period_name, period_status,
    sex_code, sex_name, age_code, age_name, amount::double as amount, value_attribute, text_value
from {{ ref('raw_statline_observations') }} o
join {{ ref('raw_statline_series') }} s using (table_id)
