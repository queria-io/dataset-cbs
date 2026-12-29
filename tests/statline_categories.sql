select table_id, observation_id, dimension_code from {{ ref('statline_categories') }}
group by table_id, observation_id, dimension_code
having count(*) <> 1 or count(category_code) <> 1
