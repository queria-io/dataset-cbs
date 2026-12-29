select
    year,
    area_level,
    area_code,
    area_name,
    municipality_code,
    municipality_name,
    district_code,
    change_code,
    population,
    male_population,
    female_population,
    population_under_15,
    population_15_24,
    population_25_44,
    population_45_64,
    population_65_over,
    households,
    single_person_households,
    multiperson_households_without_children,
    households_with_children,
    average_household_size,
    live_births,
    deaths,
    land_area_ha,
    source_url
from {{ ref('stg_regional_history') }}
where year <= 2026
order by year, area_code
