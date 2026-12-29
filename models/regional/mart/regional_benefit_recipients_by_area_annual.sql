select
    year,
    area_level,
    area_code,
    area_name,
    municipality_code,
    municipality_name,
    district_code,
    change_code,
    social_assistance_recipients,
    disability_benefit_recipients,
    unemployment_benefit_recipients,
    state_pension_recipients,
    source_url
from {{ ref('stg_regional_history') }}
where year <= 2025
order by year, area_code
