with names as (
    select o.year, c.category_code as place_code, c.category_name as place_name,
           o.measure_code, rtrim(o.text_value) as label, o.table_id
    from {{ ref('statline_observations') }} o
    join {{ ref('statline_categories') }} c using (table_id, observation_id)
    where c.dimension_code = 'Woonplaatsen'
)
select year, place_code, place_name,
    max(label) filter (measure_code = 'GM000B') as municipality_code,
    max(label) filter (measure_code = 'GM000C') as municipality_name,
    max(label) filter (measure_code = 'PV0001') as province_code,
    max(label) filter (measure_code = 'PV0002') as province_name,
    max(label) filter (measure_code = 'LD0001') as region_code,
    max(label) filter (measure_code = 'LD0002') as region_name,
    table_id
from names
group by year, place_code, place_name, table_id
