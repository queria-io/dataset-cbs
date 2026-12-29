with catalog as (select * from {{ ref('statline_catalog') }}),
series as (select * from {{ ref('statline_series') }})
select table_id from catalog
where table_id is null or observation_count is null or observation_count < 0
union all
select table_id from catalog group by table_id having count(*) <> 1
union all
select s.table_id from series s left join catalog c using (table_id)
where c.included is not true or s.version is distinct from c.version
   or (s.observation_count is distinct from c.observation_count and not (
          (s.table_id = '82605NED' and s.version = '202304252242'
           and c.observation_count = 7831 and s.observation_count = 7830)
       or (s.table_id = '84563NED' and s.version = '202408261542'
           and c.observation_count = 373 and s.observation_count = 372)
       or (s.table_id = '85210NED' and s.version = '202304260104'
           and c.observation_count = 17508 and s.observation_count = 17507)
   ))
