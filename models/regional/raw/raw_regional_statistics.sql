{% for year in range(2019, 2027) %}
select {{ year }} as year, *
from read_csv('data/{{ year }}.csv', all_varchar = true, header = true)
{{ 'union all by name' if not loop.last }}
{% endfor %}
