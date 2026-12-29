"""CBS StatLine OData。公開表のバージョン、単位、欠測理由と時間区分を保つ。"""
import csv
import hashlib
import json
import re
import time
from http.client import IncompleteRead, RemoteDisconnected
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import build_opener
from urllib.robotparser import RobotFileParser
from zipfile import BadZipFile, ZipFile

import duckdb

from pipelines.areas import NoRedirect
from pipelines.statline_exceptions import COUNT_DIFFERENCES
from pipelines.statline_zip import BASE, distribution, properties, read_zip

ROOT = "https://datasets.cbs.nl/odata/v1/CBS/"
TABLES = {
    "82056NED": "地域・世帯構成別の出生数",
    "82887NED": "施設等の世帯の年齢・性別人口",
    "86272NED": "世帯属性別の所得・支出・純資産と格差",
    "83676NED": "消費支出と費目別構成比",
    "84476NED": "世帯所得と純資産の格差",
    "83835NED": "純資産階級別の世帯数と資産",
    "83934NED": "所得・純資産の十分位境界",
    "82253NED": "家計の所得評価と経済的困難",
    "86070NED": "地域・世帯別の居住住宅",
    "83781NED": "世帯属性別の購買力の変化",
    "85271NED": "就業状態別の平均所得",
    "84184NED": "職域老齢年金の受給権",
    "86128NED": "子どもの貧困と世帯属性",
    "86130NED": "世帯属性別の貧困の深さ",
    "84825NED": "所得階級別の家賃上昇率",
    "83474NED": "人口動態・国際移動",
    "85524NED": "人口・世帯の長期統計",
    "80590ned": "労働参加・失業",
    "85773NED": "中古住宅の取引",
    "70675ned": "住宅家賃の上昇率",
    "83136NED": "消費者物価指数",
    "84575NED": "電力需給",
    "70936ned": "消費者物価指数の前年比",
    "82235NED": "住宅戸数と増減",
    "83723NED": "記録された犯罪",
    "82472NED": "自動車保有台数",
    "80509ned": "公的教育支出と修学助成",
    "37852": "健康・生活習慣・医療・死因",
    "71904ned": "農業の長期統計",
    "82469NED": "公共図書館の長期統計",
    "03763": "社会保障の長期統計",
    "71097ned": "ストライキ",
    "70061ned": "労働組合員",
    "71554ned": "石炭・石炭製品の生産と貿易",
    "80334ned": "新築住宅の建築費指数（産出価格）",
    "80444ned": "新築住宅の建築費指数（投入価格）",
    "85981NED": "マクロ経済指標",
    "83694NED": "消費者信頼感・景気判断・購買意欲",
    "70763ned": "公共図書館",
    "7425zuiv": "生乳の受け入れと乳製品生産",
    "82905NED": "世帯規模・構成・世帯内の地位",
    "70133ned": "世帯人員別の一般世帯数",
    "86292NED": "地域別の一般世帯構成",
    "86312NED": "居住地と市の対応（2026年）",
    "83625NED": "地域別の中古住宅平均取引価格",
    "85496NED": "人口の主要指標",
    "7461bev": "男女・年齢・婚姻状態別人口",
    "83834NED": "世帯属性別の資産・負債",
    "85162NED": "持ち家世帯の住宅ローン債務リスク",
    "85927NED": "地域別の家計所得勘定",
    "86097NED": "居住地と市の対応（2025年）",
    "85877NED": "居住地と市の対応（2024年）",
    "85924NED": "地域別の国民経済計算",
}
DATA = Path("data/statline")


class Client:
    def __init__(self):
        self.http = build_opener(NoRedirect)
        self.http.addheaders = [("User-Agent", "Queria-CBS")]
        self.rules = RobotFileParser()
        time.sleep(1.1)
        try:
            with self.http.open(urljoin(ROOT, "/robots.txt"), timeout=60) as response:
                self.rules.parse(response.read().decode("utf-8-sig").splitlines())
        except HTTPError as error:
            if error.code != 404:
                raise
            self.rules.parse([])

    def request(self, url):
        if not url.startswith((ROOT, BASE)) or not self.rules.can_fetch("Queria-CBS", url):
            raise PermissionError(url)
        for attempt in range(3):
            time.sleep(max(1.1, self.rules.crawl_delay("Queria-CBS") or 0))
            try:
                with self.http.open(url, timeout=180) as response:
                    return response.read()
            except HTTPError as error:
                if error.code not in (500, 502, 503, 504) or attempt == 2:
                    raise
            except (IncompleteRead, RemoteDisconnected, ConnectionError, URLError, TimeoutError):
                if attempt == 2:
                    raise
            time.sleep(2 ** (attempt + 1))

    def archive(self, entry):
        """検証したZIPだけをキャッシュする。通信失敗時は前回分を残す。"""
        url = distribution(entry)
        table = entry["Identifier"]
        path = DATA / "bulk" / (table + ".zip")
        path.parent.mkdir(exist_ok=True, parents=True)
        if path.exists():
            try:
                with ZipFile(path) as archive:
                    if same_release(properties(archive, table), entry) and archive.testzip() is None:
                        return path
            except BadZipFile:
                pass
        print(f"StatLine {table}: {entry['ObservationCount']} rows", flush=True)
        temp = path.with_suffix(".part")
        temp.write_bytes(self.request(url))
        with ZipFile(temp) as archive:
            if not same_release(properties(archive, table), entry) or archive.testzip() is not None:
                raise ValueError(f"{table}: 配布ZIPと目録の不一致")
        temp.replace(path)
        return path

    def get(self, url):
        if not url.startswith(ROOT) or not self.rules.can_fetch("Queria-CBS", url):
            raise PermissionError(url)
        return json.loads(self.request(url))

    def rows(self, path):
        url = ROOT + path
        seen = set()
        while url:
            if url in seen or urlsplit(url).path != urlsplit(ROOT + path).path:
                raise ValueError(f"Unexpected continuation: {url}")
            seen.add(url)
            page = self.get(url)
            yield from page["value"]
            link = page.get("@odata.nextLink")
            url = urljoin(url, link) if link else None

    def search(self, keyword):
        for item in self.rows("Datasets"):
            if keyword.casefold() in (item["Title"] + " " + item["Identifier"]).casefold():
                yield item

    def properties(self, table):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", table):
            raise ValueError(table)
        info = self.get(ROOT + table + "/Properties")
        if info["Identifier"] != table or info["License"] != "https://creativecommons.org/licenses/by/4.0/":
            raise ValueError(f"{table}: 識別子またはライセンスの変更")
        return info

    def snapshot(self, table, entry=None):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", table):
            raise ValueError(table)
        path = DATA / f"{table}.json"
        if path.exists():
            cached = json.loads(path.read_bytes())
            info = cached["Properties"]
            if (entry and same_release(info, entry)
                    and info["License"] == "https://creativecommons.org/licenses/by/4.0/"
                    and len(cached["Observations"]) == entry["ObservationCount"]):
                return cached
        info = self.properties(table)
        if entry and not same_release(info, entry):
            raise ValueError(f"{table}: 目録と原表の更新時点が違います")
        names = {item["name"] for item in self.rows(table)}
        allowed = {n for n in names if n.endswith("Codes") and re.fullmatch(r"[A-Za-z0-9_]+", n)}
        result = {"Properties": info}
        for name in sorted(names & (allowed | {"MeasureGroups", "Observations"})):
            result[name] = list(self.rows(f"{table}/{name}"))
        if len(result["Observations"]) != info["ObservationCount"] or info != self.properties(table):
            raise ValueError(f"{table}: 件数不一致または取得中に改定")
        temp = path.with_suffix(".part")
        temp.write_text(json.dumps(result, ensure_ascii=False))
        temp.replace(path)
        return result


def same_release(info, entry):
    keys = ("Identifier", "Version", "Modified", "ObservationsModified", "Status")
    if not all(info[k] == entry[k] for k in keys):
        return False
    expected, actual = entry["ObservationCount"], info["ObservationCount"]
    return expected == actual or (
        info["Identifier"], info["Version"], expected, actual
    ) in COUNT_DIFFERENCES


def write_catalog(entries):
    catalog = {}
    with (DATA / "catalog.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("table_id title status data_type version modified_at observation_count source_url".split())
        for entry in entries:
            table = entry["Identifier"]
            if not table or table in catalog or entry["ObservationCount"] < 0:
                raise ValueError(f"目録のIDまたは件数が不正です: {table}")
            writer.writerow([table, entry["Title"], entry["Status"], entry["DatasetType"],
                             entry["Version"], entry["Modified"], entry["ObservationCount"],
                             ROOT + quote(table, safe="")])
            catalog[table] = entry
    return catalog


def measure_title(item, groups):
    titles = [item["Title"]]
    group = item.get("MeasureGroupId")
    visited = set()
    while group is not None:
        if group in visited:
            raise ValueError("指標分類の循環")
        visited.add(group)
        titles.append(groups[group]["Title"])
        group = groups[group]["ParentId"]
    return " / ".join(reversed(titles))


def classifications(snapshot):
    """期間以外の分類軸ごとに、空白や先頭ゼロを含むコードを保持する。"""
    return {name.removesuffix("Codes"): {item["Identifier"]: item["Title"] for item in codes}
            for name, codes in snapshot.items()
            if name.endswith("Codes") and name not in ("MeasureCodes", "PeriodenCodes")}


def categories(row, labels):
    fields = {"Id", "Measure", "Perioden", "Value", "StringValue", "ValueAttribute"}
    if row.keys() - fields != labels.keys():
        raise ValueError(f"集計軸とコード表が一致しません: {(row.keys() - fields) ^ labels.keys()}")
    return [(dim, row[dim], codes[row[dim]]) for dim, codes in labels.items()]


def export(snapshots, directory=DATA):
    with (directory / "series.csv").open("w", newline="") as s, \
         (directory / "measures.csv").open("w", newline="") as m, \
         (directory / "observations.csv").open("w", newline="") as o, \
         (directory / "categories.csv").open("w", newline="") as c:
        dimensions = csv.writer(c)
        dimensions.writerow("table_id observation_id dimension_code category_code category_name".split())
        series, measures, observations = (csv.writer(f) for f in (s, m, o))
        series.writerow("table_id topic title coverage version observation_count source_url attribution license_url".split())
        measures.writerow("table_id measure_code measure_name unit decimals definition".split())
        observations.writerow("table_id observation_id measure_code period_code period_name period_status sex_code sex_name age_code age_name amount value_attribute text_value".split())
        for snapshot in snapshots:
            info = snapshot["Properties"]
            table = info["Identifier"]
            series.writerow([table, TABLES.get(table) or topic(info["Title"]), info["Title"], info["TemporalCoverage"],
                             info["Version"], info["ObservationCount"], ROOT + table,
                             info["Source"], info["License"]])
            groups = {g["Id"]: g for g in snapshot.get("MeasureGroups", [])}
            for item in snapshot["MeasureCodes"]:
                measures.writerow([table, item["Identifier"], measure_title(item, groups),
                                   (item["Unit"] or "").strip(), item["Decimals"], item["Description"]])
            periods = {p["Identifier"]: p for p in snapshot.get("PeriodenCodes", [])}
            labels = classifications(snapshot)
            for row in snapshot["Observations"]:
                for dim, code, title in categories(row, labels):
                    dimensions.writerow([table, row["Id"], dim, code, title])
                period = periods[row["Perioden"]] if periods else {}
                sex, age = row.get("Geslacht"), row.get("Leeftijd")
                observations.writerow([table, row["Id"], row["Measure"], row.get("Perioden"),
                                       period.get("Title"), period.get("Status"),
                                       sex, labels.get("Geslacht", {}).get(sex),
                                       age, labels.get("Leeftijd", {}).get(age),
                                       row["Value"], row["ValueAttribute"], row.get("StringValue")])


def topic(title):
    if "Caribisch" in title:
        return "カリブ・オランダ"
    if "prognose" in title.casefold():
        return "将来推計"
    for pattern, label in TOPICS:
        if re.search(pattern, title, re.I):
            return label
    return "その他の統計"


TOPICS = [
    ("huishoud|bevolk|gebor|geboort|huwelijk|overleden|sterfte|migratie|levensverwach|vruchtbaar|demograf|echtschei", "人口・世帯"),
    ("inkomen|financ|pensioen|hypoth|rente|krediet|schuld|vermogen|banken|loon|armoede|koopkracht|besteding|belasting|spaar|verzeker", "所得・金融"),
    ("woning|huur|vastgoed|bouwkosten", "住宅・建設"),
    ("arbeid|werkloos|beroep|werkgelegen|uitkering|werkne", "労働・社会保障"),
    ("onderwijs|scholen|leerlingen|student", "教育"),
    ("gezond|zieken|zorg|doodsoor", "医療・健康"),
    ("prijs|handel|economie|bedrijven|omzet|rekeningen|productie", "物価・産業・経済"),
    ("energie|elektric|aardgas|milieu|emissie", "エネルギー・環境"),
    ("landbouw|veehouder|dierlijke|tuinbouw", "農業"),
    ("vervoer|verkeer|voertuig|luchtvaart", "交通"),
    ("gemeent|regio|woonplaatsen|provincie", "地域"),
]

PARTS = ("series", "measures", "observations", "categories")


def selection():
    # 取得順を固定する。改定で10万行を超えても収録を継続する。
    ids = Path(__file__).with_name("statline_ids.txt").read_text().splitlines()
    if len(ids) != len(set(ids)):
        raise ValueError("原表IDの重複")
    return list(dict.fromkeys([*ids, *TABLES]))


def prepare(db, table, path, folder, revision):
    """原表単位のParquetに変換し、完了記録は全ファイル検証後に置く。"""
    outputs = [folder / f"{part}.parquet" for part in PARTS]
    stamp = folder / "complete"
    key = hashlib.sha256(revision + path.read_bytes()).hexdigest()
    if stamp.exists() and stamp.read_text() == key and all(f.is_file() for f in outputs):
        return
    snapshot = read_zip(path, table)
    folder.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=folder) as tmp:
        temp = Path(tmp)
        export([snapshot], temp)
        for part in PARTS:
            source = temp / (part + ".csv")
            dest = temp / (part + ".parquet")
            query = """select * from read_csv(?, header=true, all_varchar=true,
                       delim=',', quote='"', escape='"', sample_size=-1)"""
            db.execute(f"copy ({query}) to '{dest}' (format parquet, compression zstd)", [str(source)])
        stamp.unlink(missing_ok=True)
        for dest in outputs:
            (temp / dest.name).replace(dest)
        stamp.write_text(key)


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    client = Client()
    catalog = write_catalog(client.rows("Datasets"))
    ids = selection()
    revision = converter_revision()
    with duckdb.connect(config={"threads": 1}) as db:
        for table in ids:
            path = client.archive(catalog[table])
            prepare(db, table, path, DATA / "parts" / table, revision)
    # 明示したIDだけを公開対象にする。以前のキャッシュを混ぜない。
    (DATA / "selected.csv").write_text("table_id\n" + "\n".join(ids) + "\n")


def converter_revision():
    return Path(__file__).read_bytes() + Path(__file__).with_name("statline_zip.py").read_bytes()


if __name__ == "__main__":
    import sys

    for match in Client().search(" ".join(sys.argv[1:])):
        print(match["Identifier"], match["Title"], match["ObservationCount"], sep="\t")
