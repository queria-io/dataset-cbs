import unittest
from unittest.mock import Mock

from pipelines.statline import Client, ROOT, measure_title


class StatLineTests(unittest.TestCase):
    def setUp(self):
        self.client = Client.__new__(Client)
        self.client.rules = Mock()
        self.client.http = Mock()

    def test_pages(self):
        self.client.get = Mock(side_effect=[
            {"value": [1], "@odata.nextLink": "?$skip=1"}, {"value": [2]}
        ])
        self.assertEqual(list(self.client.rows("Datasets")), [1, 2])
        self.client.get.assert_called_with(ROOT + "Datasets?$skip=1")

    def test_repeated_link(self):
        self.client.get = Mock(return_value={"value": [], "@odata.nextLink": ROOT + "Datasets"})
        with self.assertRaises(ValueError):
            list(self.client.rows("Datasets"))

    def test_external_origin(self):
        with self.assertRaises(PermissionError):
            self.client.get("https://example.org/odata/v1/CBS/Datasets")
        self.client.http.open.assert_not_called()

    def test_license_change(self):
        self.client.get = Mock(return_value={"Identifier": "A", "License": "unknown"})
        with self.assertRaises(ValueError):
            self.client.properties("A")

    def test_nested_measure(self):
        groups = {"a": {"Title": "A", "ParentId": None}, "b": {"Title": "B", "ParentId": "a"}}
        item = {"Title": "C", "MeasureGroupId": "b"}
        self.assertEqual(measure_title(item, groups), "A / B / C")
        groups["a"]["ParentId"] = "b"
        with self.assertRaises(ValueError):
            measure_title(item, groups)


class CatalogTests(unittest.TestCase):
    def test_cache_hit_and_revision(self):
        from pipelines.statline import same_release
        info = dict(Identifier="03763", Version="1", ObservationCount=20,
                    Modified="2025", ObservationsModified="2024", Status="Regulier")
        self.assertTrue(same_release(info, dict(info)))
        for key in info:
            self.assertFalse(same_release(info, {**info, key: "changed"}))

    def test_duplicate_ids(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pipelines.statline import write_catalog
        row = dict(Identifier="03763", Version="1", ObservationCount=20, Title="test",
                   Modified="2025", DatasetType="Numeric", Status="Regulier")
        with TemporaryDirectory() as folder, patch("pipelines.statline.DATA", Path(folder)):
            with self.assertRaises(ValueError):
                write_catalog([row, row])
            self.assertIn("03763", write_catalog([row]))

    def test_reuse_verified_cache_without_http(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        info = dict(Identifier="03763", Version="1", ObservationCount=1,
                    Modified="2025", ObservationsModified="2024", Status="Regulier",
                    License="https://creativecommons.org/licenses/by/4.0/")
        with TemporaryDirectory() as folder, patch("pipelines.statline.DATA", Path(folder)):
            cached = {"Properties": info, "Observations": [{"Id": 0}]}
            (Path(folder) / "03763.json").write_text(json.dumps(cached))
            client = Client.__new__(Client)
            client.get = Mock(side_effect=RuntimeError("cache miss"))
            self.assertEqual(client.snapshot("03763", info), cached)
            client.get.assert_not_called()
            with self.assertRaisesRegex(RuntimeError, "cache miss"):
                client.snapshot("03763", {**info, "Version": "2"})
