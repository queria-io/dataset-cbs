"""CBS の統計と PDOK の境界を年ごとに取得します。"""
import csv
import hashlib
import time
from pathlib import Path
from shutil import copyfileobj
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

import openpyxl

DATA = Path("data")
FILES = {
    "2019.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb-2019.xlsx",
                  "cf14fb806abf1db8e1438cf29b3c73e76cfd627c42aaef7fbbc95cb759ce37b2"),
    "2020.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb-2020.xlsx",
                  "ac2c10b03f66d5314cd266c22154807dab245cc378a4c911a633b8506363e87a"),
    "2021.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb-2021.xlsx",
                  "c3e60474fea9021c2dbe59bc43ba6df1a1b3504aed861f96709599ec256d4113"),
    "2022.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb-2022.xlsx",
                  "43ada0deef5f3999ca26b2f8fac424ebee18cf10986bd26131cb7651246d717c"),
    "2023.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb2023.xlsx",
                  "e7e207e50ca18a2136f7bb6c11f71306a6166a386034099b637789e518b9a1ce"),
    "2024.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb2024.xlsx",
                  "e3150773066d89fa5441cdc4fd959125f0ff8821f1ecd977456ce7ccdeddd205"),
    "2025.xlsx": ("https://download.cbs.nl/regionale-kaarten/kwb%202025.xlsx",
                  "9a348ff423dc25c2944010c029674299f3ec92ba3267862938d4eb8e00a8540e"),
    "2026.xlsx": ("https://www.cbs.nl/-/media/_excel/2026/42/kwb-2026.xlsx",
                  "9400e14ad9c8d40db58d6a2e78bd7f6607645a6a77030a92976143f220fd503d"),
    "2024.zip": ("https://geodata.cbs.nl/files/Wijkenbuurtkaart/WijkBuurtkaart_2024_v3.zip",
                 "e26a1fd568d924f56e10dbe74d8859a076c321c60713aba03a5b4e46b67a3edd"),
    "2025.zip": ("https://geodata.cbs.nl/files/Wijkenbuurtkaart/WijkBuurtkaart_2025_v2.zip",
                 "7dc1602266c9a759cee46352429569769329946a35a9219d217f7d9e19cfd66c"),
    "2026.gpkg": ("https://service.pdok.nl/cbs/wijken-en-buurten-2026/atom/downloads/WijkBuurtkaart_2026_v0.gpkg",
                  "408c75b18914c9ee23314ca41b56ab409d7b383f47f3a18171f1d9a102e91075"),
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url, target):
    opener = build_opener(NoRedirect)
    opener.addheaders = [("User-Agent", "Queria-CBS")]
    rules = RobotFileParser()
    time.sleep(1.1)
    try:
        with opener.open(f"https://{urlsplit(url).netloc}/robots.txt", timeout=60) as r:
            rules.parse(r.read().decode("utf-8-sig").splitlines())
    except HTTPError as e:
        if e.code != 404:
            raise
        rules.parse([])
    if not rules.can_fetch("Queria-CBS", url):
        raise PermissionError(url)
    time.sleep(max(1.1, rules.crawl_delay("Queria-CBS") or 0))
    with opener.open(url, timeout=600) as r, target.open("wb") as f:
        copyfileobj(r, f)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract(path):
    # 入力・抽出処理・出力がすべて一致するときだけ変換を省く。
    target = path.with_suffix(".csv")
    stamp = path.with_suffix(".sha256")
    key = FILES[path.name][1] + digest(Path(__file__))
    if target.exists() and stamp.exists() and stamp.read_text() == key + digest(target):
        return

    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = book.active.values
    header = next(rows)
    fields = """
        gwb_code_10 regio gm_naam recs ind_wbi a_inw a_man a_vrouw
        a_00_14 a_15_24 a_25_44 a_45_64 a_geb a_ste a_hh a_1p_hh a_hh_z_k a_hh_m_k g_hhgro
        a_woning g_wozbag p_koopw p_huurw g_ink_pi a_opp_ha a_lan_ha a_wat_ha
        a_soz_wb a_soz_ao a_soz_ww a_soz_ow
        a_bedv a_bed_a a_bed_bf a_bed_gi a_bed_hj a_bed_kl a_bed_mn a_bed_oq a_bed_ru
        g_afs_hp g_afs_gs g_afs_kv g_afs_sc g_3km_sc""".split()
    if path.stem == "2019":
        fields[fields.index("g_wozbag")] = "g_woz"
        fields.remove("a_bed_oq")
    fields += ["a_65_79", "a_80_oo"] if path.stem == "2026" else ["a_65_oo"]
    indices = [header.index(k) for k in fields]
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for row in rows:
            if row[indices[0]]:
                writer.writerow([row[i] for i in indices])
    book.close()
    stamp.write_text(key + digest(target))


def fetch():
    DATA.mkdir(exist_ok=True)
    for name, (url, expected) in FILES.items():
        path = DATA / name
        source = path if path.exists() else path.with_suffix(".part")
        if source != path:
            download(url, source)
        if digest(source) != expected:
            raise ValueError(f"{name} の内容が違います。配布元の更新と列を確認してください。")
        if source != path:
            source.replace(path)
        if path.suffix == ".xlsx":
            extract(path)
        elif path.suffix == ".zip":
            with ZipFile(path) as z:
                member, = [n for n in z.namelist() if n.lower().endswith(".gpkg")]
                with z.open(member) as src, path.with_suffix(".gpkg").open("wb") as dest:
                    copyfileobj(src, dest)
