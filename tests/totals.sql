with areas as (select * from {{ ref('regional_indicators_by_area_annual') }})
select year from areas
group by year
having countif(area_level = 'land') != 1 or countif(area_level = 'gemeente') != 342
{% for field in ['population', 'population_under_15', 'population_15_64', 'population_65_over', 'households'] %}
    or sum({{ field }}) filter (area_level = 'gemeente') != max({{ field }}) filter (area_level = 'land')
{% endfor %}
