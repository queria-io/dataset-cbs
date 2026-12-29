with places as (select * from {{ ref('regional_places_annual') }}),
profiles as (select * from {{ ref('regional_demographics_annual') }})
select place_code from places p
left join profiles m on m.year = p.year and m.area_code = p.municipality_code
where m.area_code is null or p.province_code is null or p.place_name is null
union all
select place_code from places group by year, place_code having count(*) > 1
union all
select area_code from profiles group by year, area_code having count(*) > 1
union all
select area_code from profiles
where population <> population_under_15 + population_15_64 + population_65_over
   or single_household_pct not between 0 and 100
union all
select area_code from profiles m
where area_level = 'gemeente' and year between 2019 and 2026
  and not exists (select 1 from places p where p.year = m.year and p.municipality_code = m.area_code)
