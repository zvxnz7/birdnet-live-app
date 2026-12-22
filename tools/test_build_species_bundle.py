"""Focused tests for the species bundle builder's taxonomy CSV output."""

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT_PATH = Path(__file__).with_name("build_species_bundle.py")
SPEC = importlib.util.spec_from_file_location("build_species_bundle", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT_PATH}")
build_species_bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_species_bundle)


class RebuildTaxonomyCsvTest(unittest.TestCase):
    def build_row(self, common_names, override_common_names=None):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "taxonomy.csv"
            item = {
                "key": "Apus apus",
                "entry": {
                    "birdnet_id": "BN00001",
                    "scientific_name": "Apus apus",
                    "common_name": "Common Swift",
                    "common_names": common_names,
                },
                "override": (
                    {"common_names": override_common_names}
                    if override_common_names is not None
                    else None
                ),
                "in_model": True,
            }
            with patch.object(build_species_bundle, "TAXONOMY_CSV_PATH", output):
                build_species_bundle.rebuild_taxonomy_csv([item])

            with output.open(encoding="utf-8", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                row = next(reader)
                return row, reader.fieldnames

    def test_zh_cn_source_populates_existing_chinese_column(self):
        row, columns = self.build_row({
            "en": "Common Swift",
            "de": "Mauersegler",
            "zh_CN": "雨燕",
        })

        self.assertIn("common_name_zh-CN", columns)
        self.assertNotIn("common_name_zh_CN", columns)
        self.assertEqual(row["common_name_zh-CN"], "雨燕")
        self.assertEqual(row["common_name_en"], "Common Swift")
        self.assertEqual(row["common_name_de"], "Mauersegler")

    def test_old_spelling_remains_a_fallback_and_new_key_wins(self):
        old_spelling_row, _ = self.build_row({"zh-CN": "旧名称"})
        both_spellings_row, _ = self.build_row({
            "zh-CN": "旧名称",
            "zh_CN": "新名称",
        })

        self.assertEqual(old_spelling_row["common_name_zh-CN"], "旧名称")
        self.assertEqual(both_spellings_row["common_name_zh-CN"], "新名称")

    def test_common_name_override_keeps_precedence(self):
        row, _ = self.build_row(
            {"zh_CN": "taxonomy value"},
            override_common_names={"zh-CN": "override value"},
        )

        self.assertEqual(row["common_name_zh-CN"], "override value")


if __name__ == "__main__":
    unittest.main()
