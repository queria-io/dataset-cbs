select
    year,
    coalesce(buurtcode, wijkcode, gemeentecode, bu_code, wk_code, gm_code) as area_code,
    st_transform(geom, 'EPSG:28992', 'EPSG:4326', always_xy := true) as geometry
from {{ ref('raw_regional_boundaries') }}
where water = 'NEE'
