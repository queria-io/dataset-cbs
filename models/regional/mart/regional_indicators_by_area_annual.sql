with stats as (
    select *, area_level = 'land' or change_code = 1 as comparable
    from {{ ref('stg_regional_statistics') }}
),
linked as (
    select
        s.* exclude (comparable, dwellings, average_woz_thousand_eur, income_per_resident_thousand_eur, woz_raw, income_raw),
        h.year as housing_year,
        h.dwellings,
        h.average_woz_thousand_eur,
        case when h.year is null then 'boundary_change'
             when h.woz_raw = '.' then 'unavailable'
             when h.woz_raw is null then 'not_applicable' else 'published' end as woz_status,
        i.year as income_year,
        i.income_per_resident_thousand_eur,
        case when i.year is null then 'boundary_change'
             when i.income_raw = '.' then 'unavailable'
             when i.income_raw is null then 'not_applicable' else 'published' end as income_status
    from stats s
    left join stats h on h.area_code = s.area_code and h.year = least(s.year, 2025)
        and (s.year = h.year or s.comparable)
    left join stats i on i.area_code = h.area_code and i.year = 2024
        and (h.year = i.year or h.comparable)
)
select
    l.*,
    b.geometry,
    'https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-' || l.year as source_url
from linked l
left join {{ ref('stg_regional_boundaries') }} b using (year, area_code)
order by l.year, l.area_code
