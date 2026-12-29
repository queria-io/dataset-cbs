"""CBS の原表別配布 ZIP。展開せずに定義と観測行を同じバージョンから読む。"""
import csv
import io
import re
from zipfile import ZipFile

LICENSE = "https://creativecommons.org/licenses/by/4.0/"
BASE = "https://datasets.cbs.nl/csv/CBS/nl/"


def distribution(entry):
    table = entry["Identifier"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", table):
        raise ValueError(table)
    url = BASE + table
    if not any(item.get("DownloadUrl") == url for item in entry["Distributions"]):
        raise ValueError(f"{table}: 配布先が変更されています")
    return url


def records(archive, name):
    with archive.open(name + ".csv") as stream:
        with io.TextIOWrapper(stream, encoding="utf-8-sig", newline="") as text:
            reader = csv.DictReader(text, delimiter=";", strict=True)
            for row in reader:
                if None in row or None in row.values():
                    raise ValueError(f"{name}: 列数が不正です ({reader.line_num})")
                yield row


def properties(archive, table):
    info, = records(archive, "Properties")
    if info["Identifier"] != table or info["License"] != LICENSE:
        raise ValueError(f"{table}: 識別子またはライセンスの変更")
    info["ObservationCount"] = int(info["ObservationCount"])
    return info


def read_zip(path, table):
    with ZipFile(path) as archive:
        info = properties(archive, table)
        result = {"Properties": info}
        for member in archive.namelist():
            if member.endswith("Codes.csv") or member == "MeasureGroups.csv":
                result[member[:-4]] = list(records(archive, member[:-4]))
        for row in result["MeasureCodes"]:
            row["MeasureGroupId"] = row.get("MeasureGroupId") or None
        for row in result.get("MeasureGroups", []):
            row["ParentId"] = row.get("ParentId") or None
        # 期間には単数形の軸もある。出生世代は観測年と区別する。
        singular = "PeriodeCodes" in result and "PeriodenCodes" not in result
        if singular:
            result["PeriodenCodes"] = result.pop("PeriodeCodes")
        rows = []
        for row in records(archive, "Observations"):
            # 小数点はオランダ語でコンマ。文字列の空白や分類の先頭ゼロは保持する。
            if singular:
                row["Perioden"] = row.pop("Periode")
            row["Value"] = row["Value"].replace(",", ".") or None
            row["StringValue"] = row["StringValue"] or None
            rows.append(row)
        if len(rows) != info["ObservationCount"]:
            raise ValueError(f"{table}: 観測件数が一致しません")
        result["Observations"] = rows
        return result
