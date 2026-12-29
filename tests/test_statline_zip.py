import io
import tempfile
import unittest
from http.client import RemoteDisconnected
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from zipfile import ZipFile

import duckdb

from pipelines.statline import Client, prepare, same_release, selection
from pipelines.statline_zip import BASE, LICENSE, distribution, read_zip


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.archive = self.folder / "A.zip"
        self.entry = dict(Identifier="A", Distributions=[{"DownloadUrl": BASE + "A"}],
                          Version="001", Status="Regulier", ObservationCount=2,
                          Modified="2026", ObservationsModified="2026")
        self.client = Client.__new__(Client)
        self.client.http = Mock()
        self.client.rules = Mock()
        self.client.rules.crawl_delay.return_value = None

    def build(self, license_url=LICENSE, count=2, version="001"):
        with ZipFile(self.archive, "w") as z:
            z.writestr("Properties.csv",
                       "Identifier;Title;License;Version;ObservationCount;Status;Modified;"
                       "ObservationsModified;TemporalCoverage;Source\n"
                       f"A;Title;{license_url};{version};{count};Regulier;2026;2026;cohort;CBS\n")
            z.writestr("MeasureCodes.csv", "Identifier;MeasureGroupId;Title;Description;Unit;Decimals\n"
                       'M;;Value;"A; B";euro;1\nT;;Text;;;0\n')
            z.writestr("GroupCodes.csv", 'Identifier;Title\n001;"Example, X"\n')
            z.writestr("Observations.csv", "Id;Measure;Group;Value;StringValue;ValueAttribute\n"
                       "0;M;001;0,5;;None\n1;T;001;;001 ;None\n")

    def test_manifest(self):
        ids = selection()
        self.assertEqual(805, len(ids))
        self.assertEqual(805, len(set(ids)))
        self.assertIn("7461bev", ids)
        self.assertIn("86292NED", ids)

    def test_zip_round_trip(self):
        self.build()
        out = self.folder / "prepared"
        with duckdb.connect() as db:
            prepare(db, "A", self.archive, out, b"one")
            obs = db.execute("select amount, text_value, period_code from read_parquet(?) order by observation_id",
                             [str(out / "observations.parquet")]).fetchall()
            self.assertEqual([("0.5", None, None), (None, "001 ", None)], obs)
            rows = db.execute("select distinct category_code, category_name from read_parquet(?)",
                              [str(out / "categories.parquet")]).fetchall()
            self.assertEqual([("001", "Example, X")], rows)
            with patch("pipelines.statline.read_zip", side_effect=RuntimeError("invalidated")):
                prepare(db, "A", self.archive, out, b"one")
                with self.assertRaisesRegex(RuntimeError, "invalidated"):
                    prepare(db, "A", self.archive, out, b"two")

    def test_license_count_and_table(self):
        self.build(license_url="other")
        with self.assertRaises(ValueError):
            read_zip(self.archive, "A")
        self.build(count=3)
        with self.assertRaises(ValueError):
            read_zip(self.archive, "A")
        self.build()
        with self.assertRaises(ValueError):
            read_zip(self.archive, "B")

    def test_unexpected_host(self):
        with self.assertRaises(ValueError):
            distribution({**self.entry, "Distributions": [{"DownloadUrl": "https://example.org/A"}]})

    def test_cache_not_overwritten_when_version_changes(self):
        self.build()
        original = self.archive.read_bytes()
        cache = self.folder / "bulk" / "A.zip"
        with patch("pipelines.statline.DATA", self.folder):
            self.client.request = Mock(return_value=original)
            self.assertEqual(cache, self.client.archive(self.entry))
            self.client.archive(self.entry)
            self.client.request.assert_called_once()
            self.build(version="003")
            self.client.request.return_value = self.archive.read_bytes()
            with self.assertRaises(ValueError):
                self.client.archive({**self.entry, "Version": "002"})
            self.assertEqual(original, cache.read_bytes())

    @patch("pipelines.statline.time.sleep")
    def test_disconnect_retry_and_rate_limit_stop(self, sleep):
        self.client.http.open.side_effect = [RemoteDisconnected(), io.BytesIO(b"ok")]
        self.assertEqual(b"ok", self.client.request(BASE + "A"))
        self.assertTrue(all(call.args[0] >= 1 for call in sleep.call_args_list))
        for code in (403, 429):
            self.client.http.open.reset_mock()
            self.client.http.open.side_effect = HTTPError(BASE, code, "", {}, None)
            with self.assertRaises(HTTPError):
                self.client.request(BASE + "A")
            self.client.http.open.assert_called_once()

    def test_count_exception_only_for_exact_release(self):
        entry = {**self.entry, "Identifier": "82605NED", "Version": "202304252242",
                 "ObservationCount": 7831}
        actual = {**entry, "ObservationCount": 7830}
        self.assertTrue(same_release(actual, entry))
        self.assertFalse(same_release({**actual, "ObservationCount": 7829}, entry))
        self.assertFalse(same_release({**actual, "Version": "2"}, {**entry, "Version": "2"}))
