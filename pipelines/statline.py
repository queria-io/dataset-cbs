"""CBS StatLine OData。公開表のバージョン、単位、欠測理由と時間区分を保つ。"""
import csv
import json
import re
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import build_opener
from urllib.robotparser import RobotFileParser

from pipelines.areas import NoRedirect

ROOT = "https://datasets.cbs.nl/odata/v1/CBS/"
TABLES = {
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

    def get(self, url):
        if not url.startswith(ROOT) or not self.rules.can_fetch("Queria-CBS", url):
            raise PermissionError(url)
        time.sleep(max(1.1, self.rules.crawl_delay("Queria-CBS") or 0))
        with self.http.open(url, timeout=180) as response:
            return json.load(response)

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
        allowed = {"MeasureCodes", "PeriodenCodes", "GeslachtCodes", "LeeftijdCodes"}
        if any(n.endswith("Codes") and n not in allowed for n in names):
            raise ValueError(f"{table}: 未対応の集計軸")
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
    keys = ("Identifier", "Version", "ObservationCount", "Modified", "ObservationsModified", "Status")
    return all(info[k] == entry[k] for k in keys)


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


def export(snapshots):
    with (DATA / "series.csv").open("w", newline="") as s, \
         (DATA / "measures.csv").open("w", newline="") as m, \
         (DATA / "observations.csv").open("w", newline="") as o:
        series, measures, observations = (csv.writer(f) for f in (s, m, o))
        series.writerow("table_id topic title coverage version observation_count source_url".split())
        measures.writerow("table_id measure_code measure_name unit decimals definition".split())
        observations.writerow("table_id observation_id measure_code period_code period_name period_status sex_code sex_name age_code age_name amount value_attribute".split())
        for snapshot in snapshots:
            info = snapshot["Properties"]
            table = info["Identifier"]
            series.writerow([table, TABLES[table], info["Title"], info["TemporalCoverage"],
                             info["Version"], info["ObservationCount"], ROOT + table])
            groups = {g["Id"]: g for g in snapshot.get("MeasureGroups", [])}
            for item in snapshot["MeasureCodes"]:
                measures.writerow([table, item["Identifier"], measure_title(item, groups),
                                   item["Unit"].strip(), item["Decimals"], item["Description"]])
            periods = {p["Identifier"]: p for p in snapshot["PeriodenCodes"]}
            labels = {dim: {r["Identifier"]: r["Title"] for r in snapshot.get(dim + "Codes", [])}
                      for dim in ("Geslacht", "Leeftijd")}
            for row in snapshot["Observations"]:
                if row.get("StringValue") is not None:
                    raise ValueError(f"{table}: 数値以外の観測値")
                period = periods[row["Perioden"]]
                categories = []
                for dim, codes in labels.items():
                    code = row.get(dim)
                    categories.extend([code, codes[code] if codes else None])
                observations.writerow([table, row["Id"], row["Measure"], row["Perioden"],
                                       period["Title"], period["Status"], *categories,
                                       row["Value"], row["ValueAttribute"]])


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    client = Client()
    catalog = write_catalog(client.rows("Datasets"))
    # メモリに全原表を同時に載せず、1表ずつ変換する。
    export(client.snapshot(table, catalog[table]) for table in TABLES)


if __name__ == "__main__":
    import sys

    for match in Client().search(" ".join(sys.argv[1:])):
        print(match["Identifier"], match["Title"], match["ObservationCount"], sep="\t")
