# オランダ中央統計局（CBS）の小地域統計と境界

CBS の地域統計を全国（land）、市（gemeente）、地区（wijk）、近隣（buurt）ごとに調べられます。すべての表で1行が1年の1地域です。合計するときは地域の種類と年を一つずつ選びます。同じ年の表は year と area_code で結合できます。

|cbs.regional の表|対象年|内容|
|---|---|---|
|population_by_area_annual|2019〜2026|男女別・年齢別人口、世帯構成、平均世帯人員、陸地面積、出生・死亡（2025年まで）|
|housing_and_income_by_area_annual|2019〜2025|住宅戸数、持ち家率、賃貸住宅率、平均評価額、平均個人所得（2024年まで）|
|establishments_by_area_annual|2019〜2025|事業所総数と産業別の内訳|
|benefit_recipients_by_area_annual|2019〜2025|公的扶助・就労不能給付・失業給付・老齢年金の受給者数|
|facility_access_by_area_annual|2019〜2025|一般診療所・スーパー・保育施設・小学校への道路距離と3km以内の小学校数|
|indicators_by_area_annual|2024〜2026|境界と主要指標。住宅・所得は同じ区割りの直近公表年を併記|

## 各年の統計を調べる

全国の人口と世帯構成の変化を調べます。

```sql
SELECT year, population, households, single_person_households,
       average_household_size, live_births, deaths
FROM cbs.regional.population_by_area_annual
WHERE area_level = 'land'
ORDER BY year;
```

アムステルダム市の住宅と所得、事業所、失業給付、保育施設までの距離を同じ年で比べます。

```sql
SELECT h.year, h.dwellings, h.average_woz_thousand_eur,
       h.income_per_resident_thousand_eur, e.establishments,
       b.unemployment_benefit_recipients, f.average_daycare_distance_km
FROM cbs.regional.housing_and_income_by_area_annual h
JOIN cbs.regional.establishments_by_area_annual e USING (year, area_code)
JOIN cbs.regional.benefit_recipients_by_area_annual b USING (year, area_code)
JOIN cbs.regional.facility_access_by_area_annual f USING (year, area_code)
WHERE h.area_code = 'GM0363'
ORDER BY h.year;
```

- この5表には各年の公表値だけを入れています。未公表、原表の点（不明・信頼性不足・秘匿）、空欄（非該当）は NULL です。0 は残します。年をまたぐときは change_code を確認します。1 は前年から区割りとコードが同じ、2 はコード変更、3 は境界変更、4 は陸水境界の更新です。NULL のときは不変と判断できません。
- 事業所数は1月1日の値です。2019年は行政・教育・医療福祉を総数からも除きます。2020年からは含めます。産業別の値が伏せられた場合も総数を使えます。2019年は市の合計が1,642,265件、全国値が1,646,160件で、5件単位の丸めだけでは差を説明できません。全国の集計には area_level が land の行を使います。
- 住民から最寄り施設までの道路距離を平均した値にはフェリーも含みます。家庭医の分院は2020年から除外されるため、2019年と単純比較できません。
- 住宅評価額は2019年が住宅などの課税対象物件、2020年以降が住宅用途の登録物件に基づきます。所得の掲載範囲は2024年に大幅に狭くなります。2023年以前には変数説明の一般世帯員2,500人という掲載基準より人口が少ない地域にも公表値があります。
- 給付の種類をまたいで同じ人が含まれることがあります。合計は受給者の実人数を示しません。

## 境界と主要指標を一度に取る

次の例ではアムステルダム市とその中の地区・近隣を一度に取得します。特定の区域を調べるときは municipality_code の条件を area_code に変えます。

```sql
SELECT year, area_level, area_code, area_name, population, population_under_15,
       population_15_64, population_65_over, households, area_ha, land_area_ha,
       housing_year, dwellings, average_woz_thousand_eur, woz_status,
       income_year, income_per_resident_thousand_eur, income_status, geometry
FROM cbs.regional.indicators_by_area_annual
WHERE year = 2025 AND municipality_code = 'GM0363'
ORDER BY area_code;
```

- 人口と世帯は1月1日の値です。地区と近隣の人数は5人単位に無作為に丸められています。年齢区分の合計と総人口、近隣の合計と市の値には差が生じます。市だけ判明している人は地区・近隣に含まれません。ゼロも原表通りです。
- 地図は当年の区割りです。全国には境界がありません。統計と別の水面区画と国外を除いています。面積は整数のヘクタールで、市と全国の公表面積には別の水面区画も含まれます。
- 住宅は2025年、所得は2024年まで公表されています。統計年に未公表の項目は、CBS が毎年同じ区域・コードと判定した場合だけ直近の公表年の値を並べます。変更があれば該当年の行を直接参照してください。
- 平均 WOZ は住宅統計年の前年1月1日を基準にした課税用の評価額で、取引価格とは異なります。平均個人所得は一般世帯の全員が分母です。どちらも千ユーロ単位です。
- published は公表、unavailable は原表の点（秘匿・不明・信頼性不足の区別なし）、not_applicable は空欄、boundary_change は区割りやコードが変わり接続できない場合です。欠測は NULL にします。

## 手元で作る

uv と Git のある環境で `scripts/build.sh --local` を実行すると、統計と境界を取得し、検査した表を `target/cbs.duckdb` に作ります。再実行では検証済みの配布ファイルを使います。配布元の更新でハッシュが変わったときは、各年の列と公表状況を確認してから pipelines/areas.py を更新してください。

## 出典と利用条件

- CBS, Kerncijfers wijken en buurten [2019](https://www.cbs.nl/nl-nl/maatwerk/2024/18/kerncijfers-wijken-en-buurten-2019)・[2020](https://www.cbs.nl/nl-nl/maatwerk/2024/11/kerncijfers-wijken-en-buurten-2020)・[2021](https://www.cbs.nl/nl-nl/maatwerk/2024/11/kerncijfers-wijken-en-buurten-2021)・[2022](https://www.cbs.nl/nl-nl/maatwerk/2025/13/kerncijfers-wijken-en-buurten-2022)・[2023](https://www.cbs.nl/nl-nl/maatwerk/2025/38/kerncijfers-wijken-en-buurten-2023)・[2024](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2024)・[2025](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2025)・[2026](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2026)。公表値から年齢区分を集計し、地域コードで結びました。
- Wijk- en Buurtkaart [2024](https://api.pdok.nl/cbs/wijken-en-buurten-2024/ogc/v1)・[2025](https://api.pdok.nl/cbs/wijken-en-buurten-2025/ogc/v1)・[2026](https://api.pdok.nl/cbs/wijken-en-buurten-2026/ogc/v1)。© Kadaster / Centraal Bureau voor de Statistiek, 2024, 2025, 2026。EPSG:28992 から WGS 84 の経度・緯度に変換しました。
- データは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) です。出典・年・ライセンスを表示し、加工した場合はその内容を示してください。コードは [MIT](LICENSE.md) です。
