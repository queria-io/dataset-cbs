select
    year,
    lower(recs) as area_level,
    gwb_code_10 as area_code,
    trim(regio) as area_name,
    case when recs != 'Land' then 'GM' || substr(gwb_code_10, 3, 4) end as municipality_code,
    case when recs != 'Land' then trim(gm_naam) end as municipality_name,
    case when recs in ('Buurt','Wijk') then 'WK' || substr(gwb_code_10, 3, 6) end as district_code,
    nullif(ind_wbi, '.')::integer as change_code,
    nullif(nullif(trim(a_inw), ''), '.')::integer as population,
    nullif(nullif(trim(a_man), ''), '.')::integer as male_population,
    nullif(nullif(trim(a_vrouw), ''), '.')::integer as female_population,
    nullif(nullif(trim(a_00_14), ''), '.')::integer as population_under_15,
    nullif(nullif(trim(a_15_24), ''), '.')::integer as population_15_24,
    nullif(nullif(trim(a_25_44), ''), '.')::integer as population_25_44,
    nullif(nullif(trim(a_45_64), ''), '.')::integer as population_45_64,
    nullif(nullif(trim(case when year = 2026 then (a_65_79::integer + a_80_oo::integer)::varchar else a_65_oo end), ''), '.')::integer as population_65_over,
    nullif(nullif(trim(a_hh), ''), '.')::integer as households,
    nullif(nullif(trim(a_1p_hh), ''), '.')::integer as single_person_households,
    nullif(nullif(trim(a_hh_z_k), ''), '.')::integer as multiperson_households_without_children,
    nullif(nullif(trim(a_hh_m_k), ''), '.')::integer as households_with_children,
    replace(nullif(nullif(trim(g_hhgro), ''), '.'), ',', '.')::decimal(10, 2) as average_household_size,
    nullif(nullif(trim(a_geb), ''), '.')::integer as live_births,
    nullif(nullif(trim(a_ste), ''), '.')::integer as deaths,
    nullif(nullif(trim(a_lan_ha), ''), '.')::integer as land_area_ha,
    nullif(nullif(trim(a_woning), ''), '.')::integer as dwellings,
    nullif(nullif(trim(p_koopw), ''), '.')::integer as owner_occupied_share_pct,
    nullif(nullif(trim(p_huurw), ''), '.')::integer as rental_share_pct,
    nullif(nullif(trim(case when year = 2019 then g_woz else g_wozbag end), ''), '.')::integer as average_woz_thousand_eur,
    replace(nullif(nullif(trim(g_ink_pi), ''), '.'), ',', '.')::decimal(10, 2) as income_per_resident_thousand_eur,
    nullif(nullif(trim(a_bedv), ''), '.')::integer as establishments,
    nullif(nullif(trim(a_bed_a), ''), '.')::integer as agriculture,
    nullif(nullif(trim(a_bed_bf), ''), '.')::integer as industry_and_energy,
    nullif(nullif(trim(a_bed_gi), ''), '.')::integer as trade_and_hospitality,
    nullif(nullif(trim(a_bed_hj), ''), '.')::integer as transport_and_communication,
    nullif(nullif(trim(a_bed_kl), ''), '.')::integer as finance_and_real_estate,
    nullif(nullif(trim(a_bed_mn), ''), '.')::integer as business_services,
    nullif(nullif(trim(a_bed_oq), ''), '.')::integer as public_services,
    nullif(nullif(trim(a_bed_ru), ''), '.')::integer as other_services,
    nullif(nullif(trim(a_soz_wb), ''), '.')::integer as social_assistance_recipients,
    nullif(nullif(trim(a_soz_ao), ''), '.')::integer as disability_benefit_recipients,
    nullif(nullif(trim(a_soz_ww), ''), '.')::integer as unemployment_benefit_recipients,
    nullif(nullif(trim(a_soz_ow), ''), '.')::integer as state_pension_recipients,
    replace(nullif(nullif(trim(g_afs_hp), ''), '.'), ',', '.')::decimal(10, 2) as average_gp_distance_km,
    replace(nullif(nullif(trim(g_afs_gs), ''), '.'), ',', '.')::decimal(10, 2) as average_supermarket_distance_km,
    replace(nullif(nullif(trim(g_afs_kv), ''), '.'), ',', '.')::decimal(10, 2) as average_daycare_distance_km,
    replace(nullif(nullif(trim(g_afs_sc), ''), '.'), ',', '.')::decimal(10, 2) as average_primary_school_distance_km,
    replace(nullif(nullif(trim(g_3km_sc), ''), '.'), ',', '.')::decimal(10, 2) as average_primary_schools_within_3km,
    'https://www.cbs.nl/nl-nl/maatwerk/' ||
        case year
            when 2019 then '2024/18'
            when 2020 then '2024/11'
            when 2021 then '2024/11'
            when 2022 then '2025/13'
            when 2023 then '2025/38'
            else '2026/42'
        end || '/kerncijfers-wijken-en-buurten-' || year as source_url
from {{ ref('raw_regional_statistics') }}
