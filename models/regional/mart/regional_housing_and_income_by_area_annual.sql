select
    year,
    area_level,
    area_code,
    area_name,
    municipality_code,
    municipality_name,
    district_code,
    change_code,
    dwellings,
    owner_occupied_share_pct,
    rental_share_pct,
    average_woz_thousand_eur,
    income_per_resident_thousand_eur,
    source_url
from {{ ref('stg_regional_history') }}
where year <= 2025
order by year, area_code
