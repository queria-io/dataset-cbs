with prices as (
    select year, c.category_code as area_code, o.amount as resale_price_eur
    from {{ ref('statline_observations') }} o
    join {{ ref('statline_categories') }} c using (table_id, observation_id)
    where o.table_id = '83625NED' and c.dimension_code = 'RegioS'
      and o.measure_code = 'M001534' and o.period_type = 'JJ'
),
population as (
    select *, population_15_24 + population_25_44 + population_45_64 as population_15_64
    from {{ ref('regional_population_by_area_annual') }}
    where area_level in ('land', 'gemeente')
)
select
    'NL' as country_code, p.year, p.area_level, p.area_code, p.area_name,
    p.population, p.population_under_15, p.population_15_64, p.population_65_over,
    p.households, p.single_person_households, p.average_household_size,
    100.0 * p.population_under_15 / nullif(p.population, 0) as under_15_pct,
    100.0 * p.population_15_64 / nullif(p.population, 0) as age_15_64_pct,
    100.0 * p.population_65_over / nullif(p.population, 0) as age_65_over_pct,
    100.0 * p.single_person_households / nullif(p.households, 0) as single_household_pct,
    100.0 * p.population / nullif(p.land_area_ha, 0) as people_per_land_km2,
    r.resale_price_eur
from population p
left join prices r on r.year = p.year
    and r.area_code = case when p.area_level = 'land' then 'NL01' else p.area_code end
