{% set tables = ['population', 'housing_and_income', 'benefit_recipients', 'establishments', 'facility_access'] %}
with population as (select * from {{ ref('regional_population_by_area_annual') }})
select year, 'population' as subject from population
group by year
having countif(area_level = 'land') != 1
{% for field in ['population', 'households', 'male_population', 'female_population', 'single_person_households', 'households_with_children'] %}
    or sum({{ field }}) filter (area_level = 'gemeente') is distinct from max({{ field }}) filter (area_level = 'land')
{% endfor %}
union all
select year, 'housing' from {{ ref('regional_housing_and_income_by_area_annual') }}
group by year
having sum(dwellings) filter (area_level = 'gemeente') is distinct from max(dwellings) filter (area_level = 'land')
{% for table in tables %}
union all
select year, '{{ table }}'
from {{ ref('regional_' ~ table ~ '_by_area_annual') }}
group by year, area_code
having area_code is null or count(*) != 1
union all
select year, '{{ table }}' from (
    select year, area_code from {{ ref('stg_regional_history') }}
    where year <= {{ 2026 if table == 'population' else 2025 }}
    except
    select year, area_code from {{ ref('regional_' ~ table ~ '_by_area_annual') }}
)
{% endfor %}
