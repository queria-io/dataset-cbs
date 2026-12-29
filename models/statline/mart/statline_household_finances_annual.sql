-- CBS 86272NED は所得のある一般世帯が対象。金額の千ユーロをユーロに直す。
select
    o.year,
    c.category_code as household_code,
    c.category_name as household_group,
    o.period_status,
    max(amount) filter (measure_code = '1050010') as households_thousands,
    1000 * max(amount) filter (measure_code = 'M000220') as mean_disposable_income_eur,
    1000 * max(amount) filter (measure_code = 'M000222') as mean_equivalised_income_eur,
    1000 * max(amount) filter (measure_code = 'M003232') as mean_spending_eur,
    1000 * max(amount) filter (measure_code = 'M000939') as median_net_wealth_eur,
    max(amount) filter (measure_code = 'M008371') as poverty_pct,
    max(amount) filter (measure_code = 'M006770') as income_gini,
    max(amount) filter (measure_code = 'M005905') as wealth_gini
from {{ ref('statline_observations') }} o
join {{ ref('statline_categories') }} c using (table_id, observation_id)
where o.table_id = '86272NED' and c.dimension_code = 'KenmerkenVanHuishoudens'
  and o.period_type = 'JJ'
group by o.year, c.category_code, c.category_name, o.period_status
