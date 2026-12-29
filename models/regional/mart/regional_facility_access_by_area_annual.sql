select
    year,
    area_level,
    area_code,
    area_name,
    municipality_code,
    municipality_name,
    district_code,
    change_code,
    average_gp_distance_km,
    average_supermarket_distance_km,
    average_daycare_distance_km,
    average_primary_school_distance_km,
    average_primary_schools_within_3km,
    source_url
from {{ ref('stg_regional_history') }}
where year <= 2025
order by year, area_code
