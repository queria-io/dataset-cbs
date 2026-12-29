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
