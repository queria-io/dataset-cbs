{% for year in [2024, 2025, 2026] %}
{% for layer, old, new in [('gemeenten','gemeentecode','gm_code'), ('wijken','wijkcode','wk_code'), ('buurten','buurtcode','bu_code')] %}
select {{ year }} as year, {{ new if year == 2026 else old }}, water, geom
from st_read('data/{{ year }}.gpkg', layer = '{{ layer }}')
{{ 'union all by name' if not loop.last }}
{% endfor %}
{{ 'union all by name' if not loop.last }}
{% endfor %}
