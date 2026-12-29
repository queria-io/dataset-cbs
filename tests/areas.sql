with areas as (select * from {{ ref('regional_indicators_by_area_annual') }})
select year, area_code
from areas
where (area_level != 'land' and (geometry is null or st_isempty(geometry)))
   or least(population, population_under_15, population_15_64, population_65_over, households, land_area_ha) < 0
   or (income_status = 'published') != (income_per_resident_thousand_eur is not null)
   or (woz_status = 'published') != (average_woz_thousand_eur is not null)
union all
select year, area_code from areas group by year, area_code having count(*) != 1
