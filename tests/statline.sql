with obs as (select * from {{ ref('statline_observations') }}),
series as (select * from {{ ref('statline_series') }}),
measures as (select * from {{ ref('statline_measures') }})
select table_id from series s
where observation_count <> (select count(*) from obs o where o.table_id = s.table_id)
   or observation_count is null or observation_count = 0
   or license_url is distinct from 'https://creativecommons.org/licenses/by/4.0/'
union all
select table_id from obs
where measure_name is null or observation_id is null or (year is null and table_id in ('86312NED', '86097NED', '85877NED'))
   or (amount is null and text_value is null and value_attribute = 'None')
   or table_id not in (select table_id from series)
union all
select table_id from obs group by table_id, observation_id having count(*) > 1
union all
select table_id from measures group by table_id, measure_code having count(*) > 1
union all
select table_id from series group by table_id having count(*) > 1
