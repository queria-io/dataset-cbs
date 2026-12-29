select
    year,
    lower(recs) as area_level,
    gwb_code_10 as area_code,
    trim(regio) as area_name,
    case when recs != 'Land' then 'GM' || substr(gwb_code_10, 3, 4) end as municipality_code,
    case when recs != 'Land' then trim(gm_naam) end as municipality_name,
    case when recs in ('Buurt','Wijk') then 'WK' || substr(gwb_code_10, 3, 6) end as district_code,
    nullif(ind_wbi, '.')::integer as change_code,
    a_inw::integer as population,
    a_00_14::integer as population_under_15,
    a_15_24::integer + a_25_44::integer + a_45_64::integer as population_15_64,
    case when year = 2026 then a_65_79::integer + a_80_oo::integer
         else a_65_oo::integer end as population_65_over,
    a_hh::integer as households,
    a_opp_ha::integer as area_ha,
    a_lan_ha::integer as land_area_ha,
    a_wat_ha::integer as water_area_ha,
    nullif(a_woning, '.')::integer as dwellings,
    nullif(g_wozbag, '.')::integer as average_woz_thousand_eur,
    replace(nullif(g_ink_pi, '.'), ',', '.')::decimal(8,1) as income_per_resident_thousand_eur,
    g_wozbag as woz_raw,
    g_ink_pi as income_raw
from {{ ref('raw_regional_statistics') }}
where year >= 2024
