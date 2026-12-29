# オランダ中央統計局（CBS）の地域統計と StatLine

## 人口・世帯と住宅価格を比較する

`cbs.regional.demographics_annual` は全国と各市の年次表です。15歳未満、15〜64歳、65歳以上の人数と割合、単独世帯割合、陸地の人口密度、中古住宅の平均取引価格を同じ行で比較できます。

```sql
SELECT year, area_name, population, households, round(age_65_over_pct, 1) AS age_65_pct,
       round(single_household_pct, 1) AS single_pct, resale_price_eur
FROM cbs.regional.demographics_annual
WHERE area_code IN ('GM0363', 'GM0599') AND year = 2025
ORDER BY area_name;
```

- 人口・一般世帯は1月1日現在です。日本の国勢調査は10月1日現在です。年齢不詳を除くか、施設入所者を世帯に含めるか、面積に水域を含めるかを比較前にそろえてください。
- 年齢割合の分母は総人口、単独世帯割合の分母は一般世帯数です。一般世帯の平均人員は CBS の公表値です。住宅価格は暦年中の個人による既存住宅の平均購入額で、評価額や価格指数とは異なります。
- 人口と世帯は地域統計で統一しています。StatLine の 86292NED は世帯構成の内訳を調べるのに使えます。原表間で世帯数が異なる場合があります。

## 地名から市を引く

`cbs.regional.places_annual` は2019〜2026年の住所・建物登録簿（BAG）の居住地から市、州、地方を引くための表です。居住地名は重複するため、対象年と居住地コードで識別します。以下は地名から所属市の統計を引く例です。境界を取得する場合は同じ年の indicators_by_area_annual の area_code に municipality_code を結合します。市の人口や境界を居住地自体の値として扱わないでください。個別の住所や建物の座標は含みません。

```sql
SELECT p.place_code, p.place_name, p.municipality_code, p.municipality_name,
       p.province_name, m.population AS municipality_population
FROM cbs.regional.places_annual p
JOIN cbs.regional.demographics_annual m
  ON m.year = p.year AND m.area_code = p.municipality_code
WHERE p.year = 2026 AND lower(p.place_name) = 'aadorp';
```

## 家計の金融統計を調べる

`cbs.statline.household_finances_annual` は所得のある一般世帯を対象にした CBS 86272NED の年次表です。世帯全体と単独世帯の可処分所得、支出、純資産中央値をユーロで比較できます。世帯数の単位は千世帯です。支出の調査がない年は値が空欄です。世帯属性は総数、構成、主な所得源、年齢などが重複するので合算しません。

```sql
SELECT year, household_group, mean_disposable_income_eur, mean_spending_eur,
       median_net_wealth_eur, income_gini, period_status
FROM cbs.statline.household_finances_annual
WHERE household_code IN ('1050010', '1050015') AND year >= 2020
ORDER BY year, household_code;
```

原表 86272NED の等価可処分所得と貧困割合はオランダの定義です。国をまたいで比較する場合は、世帯の対象範囲、税と社会保険料、等価尺度、通貨と物価の基準を確認してください。

`cbs.statline.categories` は各観測行の期間以外の分類を保持します。分類軸が複数あるときは軸ごとに条件を指定します。分類を絞らずに結合して合計すると二重計上になります。以下は全一般世帯の純資産の中央値を千ユーロからユーロに換算する例です。

```sql
SELECT o.year, o.amount * 1000 AS median_net_wealth_eur, o.period_status
FROM cbs.statline.observations o
JOIN cbs.statline.categories h USING (table_id, observation_id)
JOIN cbs.statline.categories a USING (table_id, observation_id)
WHERE o.table_id = '83834NED' AND o.measure_code = 'M000939'
  AND h.dimension_code = 'KenmerkenVanHuishoudens' AND h.category_code = '1050010'
  AND a.dimension_code = 'Vermogensbestanddelen' AND a.category_code = 'T001126'
ORDER BY o.year;
```

## StatLine で全国と地域の推移を調べる

### 目録を検索する

`cbs.statline.catalog` は CBS の全原表の目録です。included が真の原表には観測値があります。Regulier は通常の統計、Gediscontinueerd は更新終了、Vervallen は失効です。終了した原表には後継の統計と重複する期間があります。観測行数には非該当も含まれます。

```sql
SELECT status, count(*) AS tables, sum(observation_count) AS observations,
       count(*) FILTER (WHERE included) AS loaded_tables
FROM cbs.statline.catalog
GROUP BY status ORDER BY status;
```

### 収録した統計

2026年12月29日に CBS の [目録](https://datasets.cbs.nl/odata/v1/CBS/Datasets) で通常更新中かつ10万行以下だった803原表と、それより大きい年齢別人口 7461bev、地域別世帯構成 86292NED を収録対象にしています。対象IDを固定しているため、その後に件数が増えても収録を続けます。全国以外に地域別、カリブ・オランダ、将来推計の統計も含みます。実績と予測の区別は原表名と出典を確認してください。

目録の公称件数は catalog.observation_count、配布 ZIP の実件数は series.observation_count で確認できます。2026年12月29日の取得では、貿易 82605NED（7,830行）、繁殖鳥 84563NED（372行）、居住地 85210NED（17,507行）はそれぞれ目録より1行少なく、ZIP 内の定義と一致します。これら3表には OData の Observations がなく、差の理由は未確認です。配布ファイルにない行は補っていません。

原表を選ぶ例です。分野名は検索補助用です。原表の定義と分類は出典を参照してください。

```sql
SELECT table_id, topic, title, coverage, observation_count, source_url
FROM cbs.statline.series
WHERE table_id IN ('82056NED', '82887NED', '83676NED', '83835NED', '83934NED',
                   '84184NED', '84476NED', '84825NED', '86128NED', '86272NED')
ORDER BY table_id;
```

代表的な原表を以下に示します。各系列の開始時期は指標によって異なります。

|分野|原表ID|開始年|
|---|---|---|
|人口・世帯の長期統計|85524NED|1899|
|電力需給|84575NED|1929|
|住宅家賃の上昇率|70675ned|1959|
|消費者物価指数|83136NED|1969|
|人口動態・国際移動|83474NED|1995|
|中古住宅の取引|85773NED|1995|
|労働参加・失業|80590ned|2003|
|消費者物価指数の前年比|70936ned|1963|
|住宅戸数と増減|82235NED|1921|
|記録された犯罪|83723NED|1948|
|自動車保有台数|82472NED|1927|
|公的教育支出と修学助成|80509ned|1900|
|健康・生活習慣・医療・死因|37852|1900|
|農業の長期統計|71904ned|1851|
|公共図書館の長期統計|82469NED|1900|
|社会保障の長期統計|03763|1900|
|ストライキ|71097ned|1901|
|労働組合員|70061ned|1901|
|石炭・石炭製品の生産と貿易|71554ned|1802|
|新築住宅の建築費指数（産出価格）|80334ned|1914|
|新築住宅の建築費指数（投入価格）|80444ned|1990|
|マクロ経済指標|85981NED|2006|
|消費者信頼感・景気判断・購買意欲|83694NED|2017|
|公共図書館|70763ned|1999|
|生乳の受け入れと乳製品生産|7425zuiv|1995|
|世帯規模・構成・世帯内の地位|82905NED|1995|
|世帯人員別の一般世帯数|70133ned|1995|
|地域別の一般世帯構成|86292NED|2014|
|居住地と市の対応（2026年）|86312NED|2026|
|地域別の中古住宅平均取引価格|83625NED|1995|
|人口の主要指標|85496NED|1950|
|男女・年齢・婚姻状態別人口|7461bev|1950|
|世帯属性別の資産・負債|83834NED|2006|
|持ち家世帯の住宅ローン債務リスク|85162NED|2006|
|地域別の家計所得勘定|85927NED|2015|
|居住地と市の対応（2025年）|86097NED|2025|
|居住地と市の対応（2024年）|85877NED|2024|
|地域別の国民経済計算|85924NED|1995|

- `cbs.statline.series` は収録原表のバージョン・対象期間・観測行数・出典です。
- `cbs.statline.measures` は指標の分類・定義・単位です。原表IDと指標コードで観測値に結合できます。
- `cbs.statline.observations` は原表の1観測につき1行です。行IDは改定で変わり得るため、比較には原表ID・指標コード・期間と各分類軸のコードを指定します。観測値の数は人や世帯の実数ではありません。

中古住宅の月別平均取引価格と、15歳以上75歳未満の男女計の季節調整済み失業率を調べます。価格は取引された住宅の構成にも左右されます。

```sql
SELECT period_code, measure_name, amount, unit, period_status
FROM cbs.statline.observations
WHERE period_type = 'MM' AND year >= 2024 AND amount IS NOT NULL
  AND ((table_id = '85773NED' AND measure_code = 'M001534')
    OR (table_id = '80590ned' AND measure_code = 'M004210'
        AND sex_code = 'T001038' AND age_code = '52052'))
ORDER BY period_code, table_id;
```

地域統計の全国人口と、StatLine の1月初めの人口を照合します。

```sql
SELECT p.year, p.population, s.amount, p.population - s.amount AS difference
FROM cbs.regional.population_by_area_annual p
LEFT JOIN cbs.statline.observations s
  ON s.table_id = '83474NED' AND s.measure_code = 'M000098'
 AND s.period_code = p.year || 'MM01'
WHERE p.area_level = 'land'
ORDER BY p.year;
```

JJ は年、KW は四半期、MM は月です。公共図書館の XX は同年で集計対象が異なる値です。period_name で対象を確認してください。消費者物価指数の X0 は2012年以降との比較用に再計算された2011年の月次値です。基準年の異なる指数や総数と内訳を混ぜず、原表の単位を確認してください。Definitief は確定、Voorlopig と NaderVoorlopig は暫定です。値の注記 None は注記なし、Impossible は非該当です。非該当の値は NULL にしています。

### 取得と更新

API キーは不要です。`uv run python -m pipelines.statline woning` で原表名・IDを検索できます。

1. 目録を取得して、`pipelines/statline_ids.txt` の順に処理します。人口・世帯、家計・金融、地域の比較に使う統計を優先しています。`pipelines/statline.py` の TABLES のみで指定した原表も含めます。
2. 目録が示す原表ごとの公式 ZIP を取得します。解凍前の原本を data/statline/bulk に保存します。破損や変更がなければ再利用します。ライセンス、バージョン、件数が合わない場合は停止します。403・429 は再試行しません。
3. 観測値、指標定義、分類を原表単位で Parquet に変換します。処理が中断したときは同じビルドを再実行できます。原本または変換コードが変われば変換し直します。初回やキャッシュのない環境では全対象表を取得します。

数値は amount、文字列は text_value に保持します。期間軸がなく対象年が単年なら year にその年を入れます。出生世代などから統計年を推定しません。単年が特定できない場合には、原表の coverage と categories を確認してください。

## 地域統計と境界

CBS の地域統計を全国（land）、市（gemeente）、地区（wijk）、近隣（buurt）ごとに調べられます。以下の地域統計6表では1行が1年の1地域です。合計するときは地域の種類と年を一つずつ選びます。地域統計の同じ年の表は year と area_code で結合できます。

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

- CBS, [StatLine](https://datasets.cbs.nl/odata/v1/CBS/Datasets)。地域別住宅取引 83625NED は CBS と Kadaster、地名は CBS による BAG の集計です。生乳・乳製品の原表 7425zuiv は © RVO、出典 CBS。全原表の識別子・表名・更新状況・件数などを目録に収録しました。各原表の提供者表示は series.attribution、ライセンスは series.license_url にあります。再利用時は CBS と各原表の提供者、出典と加工内容を明記してください。指標の階層を展開し、期間と区分のラベルを結合しました。
- CBS, Kerncijfers wijken en buurten [2019](https://www.cbs.nl/nl-nl/maatwerk/2024/18/kerncijfers-wijken-en-buurten-2019)・[2020](https://www.cbs.nl/nl-nl/maatwerk/2024/11/kerncijfers-wijken-en-buurten-2020)・[2021](https://www.cbs.nl/nl-nl/maatwerk/2024/11/kerncijfers-wijken-en-buurten-2021)・[2022](https://www.cbs.nl/nl-nl/maatwerk/2025/13/kerncijfers-wijken-en-buurten-2022)・[2023](https://www.cbs.nl/nl-nl/maatwerk/2025/38/kerncijfers-wijken-en-buurten-2023)・[2024](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2024)・[2025](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2025)・[2026](https://www.cbs.nl/nl-nl/maatwerk/2026/42/kerncijfers-wijken-en-buurten-2026)。公表値から年齢区分を集計し、地域コードで結びました。
- Wijk- en Buurtkaart [2024](https://api.pdok.nl/cbs/wijken-en-buurten-2024/ogc/v1)・[2025](https://api.pdok.nl/cbs/wijken-en-buurten-2025/ogc/v1)・[2026](https://api.pdok.nl/cbs/wijken-en-buurten-2026/ogc/v1)。© Kadaster / Centraal Bureau voor de Statistiek, 2024, 2025, 2026。EPSG:28992 から WGS 84 の経度・緯度に変換しました。
- データは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) です。出典・年・ライセンスを表示し、加工した場合はその内容を示してください。コードは [MIT](LICENSE.md) です。
