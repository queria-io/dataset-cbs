with source_rows as (
    select year, category_code, measure_code, unit, amount
    from {{ ref('statline_observations') }} o
    join {{ ref('statline_categories') }} c using (table_id, observation_id)
    where table_id = '86272NED' and dimension_code = 'KenmerkenVanHuishoudens'
      and period_type = 'JJ'
), converted as (select * from {{ ref('statline_household_finances_annual') }})
select year from source_rows
group by year, category_code, measure_code having count(*) > 1
union all
select year from source_rows
where (measure_code in ('M000220','M000222','M003232','M000939') and unit is distinct from '1 000 euro')
   or (measure_code = '1050010' and unit is distinct from 'x 1 000')
   or (measure_code = 'M008371' and unit is distinct from '%')
   or (measure_code in ('M006770','M005905') and unit is distinct from 'Ginicoëfficiënt')
union all
select year from converted group by year, household_code having count(*) > 1
union all
select year from converted where poverty_pct not between 0 and 100
union all
select year from converted group by year having countif(household_code = '1050010') <> 1
union all
select 0 where not exists (select 1 from converted)
