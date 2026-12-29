select
    year,
    area_level,
    area_code,
    area_name,
    municipality_code,
    municipality_name,
    district_code,
    change_code,
    establishments,
    agriculture,
    industry_and_energy,
    trade_and_hospitality,
    transport_and_communication,
    finance_and_real_estate,
    business_services,
    public_services,
    other_services,
    source_url
from {{ ref('stg_regional_history') }}
where year <= 2025
order by year, area_code
