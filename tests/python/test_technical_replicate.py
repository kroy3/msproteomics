"""Explicit technical replicates in the samplesheet SDRF and qpx run metadata."""

import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bin"))
from generate_sdrf import generate_sdrf

TECH = "comment[technical replicate]"


class TestTechnicalReplicate(unittest.TestCase):
    def generate(self, contents):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        sheet = Path(tmp.name) / "samplesheet.csv"
        sheet.write_text(contents)
        output = sheet.with_suffix(".sdrf.tsv")
        database = ROOT / "tests" / "fixtures" / "iproteomes" / "test.fasta"
        generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(output), str(database))
        return output

    def rows(self, contents):
        with self.generate(contents).open(newline="") as fh:
            return list(csv.DictReader(fh, delimiter="\t"))

    def test_absent_and_blank_columns_give_identical_sdrfs(self):
        absent = self.generate("sample,spectra\nA,a1.mzML\nA,a2.mzML\n")
        blank = self.generate("sample,spectra,technical_replicate\nA,a1.mzML,\nA,a2.mzML,\n")
        self.assertNotIn(TECH, absent.read_text())
        self.assertEqual(absent.read_bytes(), blank.read_bytes())

    def test_explicit_values_follow_each_injection(self):
        rows = self.rows(
            "sample,spectra,technical_replicate\n"
            "A,a3.mzML,003\nA,a1.mzML,1\nA,a2.mzML,2\n"
        )
        self.assertEqual([row[TECH] for row in rows], ["3", "1", "2"])

    def test_partial_column_names_the_missing_files(self):
        with self.assertRaises(SystemExit) as error:
            self.generate("sample,spectra,technical_replicate\nA,a1.mzML,\nA,a2.mzML,2\nB,b.mzML,\n")
        for detail in ("technical_replicate", "a1.mzML", "b.mzML", "every row"):
            self.assertIn(detail, str(error.exception))
        self.assertNotIn("a2.mzML", str(error.exception))

    def test_technical_replicate_does_not_change_other_fields(self):
        rows = self.rows(
            "sample,spectra,bioreplicate,fraction,label,technical_replicate\n"
            "A,a1.mzML,7,1,TMT126,4\nA,a2.mzML,7,2,TMT126,4\n"
        )
        self.assertEqual([row[TECH] for row in rows], ["4", "4"])
        self.assertEqual([row["characteristics[biological replicate]"] for row in rows], ["7", "7"])
        self.assertEqual([row["comment[fraction identifier]"] for row in rows], ["1", "2"])
        self.assertEqual([row["comment[label]"] for row in rows], ["NT=TMT126", "NT=TMT126"])

    def test_invalid_values_name_the_column(self):
        for value in ("0", "-1", "1.5", "text"):
            with self.subTest(value=value):
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    self.generate(f"sample,spectra,technical_replicate\nA,a.mzML,{value}\n")
                self.assertIn("technical_replicate", stderr.getvalue() + str(error.exception))

    def test_qpx_obs_keeps_the_value_for_each_run(self):
        from qpx_export_lib import sdrf_obs_table

        path = self.generate("sample,spectra,technical_replicate\nA,a2.mzML,2\nA,a1.mzML,1\n")
        obs = sdrf_obs_table(path)
        self.assertEqual(obs["comment_technical_replicate"].to_dict(), {"a2": "2", "a1": "1"})
        absent = self.generate("sample,spectra\nA,a1.mzML\nA,a2.mzML\n")
        self.assertNotIn("comment_technical_replicate", sdrf_obs_table(absent).columns)
