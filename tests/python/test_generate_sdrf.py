"""Tests for bin/generate_sdrf.py: the bookkeeping SDRF uses FragPipe's organism guess."""

import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / "bin"
sys.path.insert(0, str(BIN))
_spec = importlib.util.spec_from_file_location("generate_sdrf", BIN / "generate_sdrf.py")
gs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gs)
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "iproteomes"


class TestOrganism(unittest.TestCase):
    def organism_column(self, organism: str, database: Path) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text("sample,spectra,condition\nA,a.mzML,c1\nB,b.mzML,c2\n")
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": organism}, str(out), str(database))
            with open(out, newline="") as fh:
                return [r["characteristics[organism]"] for r in csv.DictReader(fh, delimiter="\t")]

    def test_given_organism_is_written_as_is(self):
        self.assertEqual(self.organism_column("Mus musculus", FIXTURES / "organisms.fasta"), ["Mus musculus"] * 2)

    def test_empty_organism_takes_the_most_frequent_os_of_the_database(self):
        self.assertEqual(self.organism_column("", FIXTURES / "organisms.fasta"), ["Saccharomyces cerevisiae"] * 2)

    def test_database_without_os_gives_not_available(self):
        self.assertEqual(self.organism_column("", FIXTURES / "test.fasta"), ["not available"] * 2)

    def test_guess_is_the_fragpipe_sdrf_implementation(self):
        self.assertIs(gs.fragpipe_sdrf.guess_organism, sys.modules["fragpipe_sdrf"].guess_organism)


class TestAcquisitionMethod(unittest.TestCase):
    """comment[proteomics data acquisition method] is each file's method (FragPipe data type), else the mode's."""

    COLUMN = "comment[proteomics data acquisition method]"

    def methods(self, params: dict) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text("sample,spectra,condition\nA,/data/a_dda.mzML,c1\nB,s3://bucket/b_dia.mzML,c1\n")
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens", **params}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return {row["comment[data file]"]: row[self.COLUMN] for row in csv.DictReader(fh, delimiter="\t")}

    def test_without_per_file_methods_every_row_has_the_mode_method(self):
        methods = self.methods({"acquisition_method": "DIA"})
        self.assertEqual(set(methods.values()), {gs.ACQUISITION_METHOD["DIA"]})

    def test_fragpipe_dia_file_is_dia_and_dda_file_is_dda(self):
        methods = self.methods({"acquisition_method": "DDA", "acquisition_by_file": {"a_dda.mzML": "DDA", "b_dia.mzML": "DIA"}})
        self.assertEqual(methods, {
            "a_dda.mzML": "NT=Data-dependent acquisition;AC=PRIDE:0000627",
            "b_dia.mzML": "NT=Data-independent acquisition;AC=PRIDE:0000450",
        })

    def test_file_missing_from_the_map_has_the_mode_method(self):
        methods = self.methods({"acquisition_method": "DDA", "acquisition_by_file": {"b_dia.mzML": "DIA"}})
        self.assertEqual(methods["a_dda.mzML"], gs.ACQUISITION_METHOD["DDA"])

    def test_large_map_on_stdin_matches_inline_json_and_reaches_qpx(self):
        from qpx_export_lib import sdrf_obs_table

        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "samples.csv"
            sheet.write_text("sample,spectra,technical_replicate\nA,/data/O'Brien.raw,1\nA,s3://bucket/run.2.d,2\n")
            output = sheet.with_suffix(".tsv")
            cmd = [
                sys.executable, str(BIN / "generate_sdrf.py"), "--input", str(sheet),
                "--database", str(FIXTURES / "test.fasta"), "--output", str(output), "--params",
            ]
            methods = {"O'Brien.raw": "DDA", "run.2.d": "DIA"}
            params = {"organism": "Homo sapiens", "acquisition_by_file": methods}
            subprocess.run([*cmd, json.dumps(params)], check=True)
            expected = output.read_bytes()
            # A cohort's file map can exceed the maximum size of one command-line argument.
            methods.update({f"long_experiment_name_{i}.mzML": "DIA" for i in range(5000)})
            subprocess.run([*cmd, "-"], input=json.dumps(params), text=True, check=True)
            self.assertEqual(output.read_bytes(), expected)
            obs = sdrf_obs_table(output)
            self.assertEqual(
                obs["comment_proteomics_data_acquisition_method"].to_dict(),
                {"O'Brien": gs.ACQUISITION_METHOD["DDA"], "run.2": gs.ACQUISITION_METHOD["DIA"]},
            )
            self.assertEqual(obs["comment_technical_replicate"].tolist(), ["1", "2"])


if __name__ == "__main__":
    unittest.main()


class TestFraction(unittest.TestCase):
    """comment[fraction identifier] is the samplesheet fraction, 1 when blank or absent (parseSamplesheet)."""

    def fractions(self, samplesheet):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(samplesheet)
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return [r["comment[fraction identifier]"] for r in csv.DictReader(fh, delimiter="\t")]

    def test_blank_fraction_cell_is_fraction_1(self):
        self.assertEqual(self.fractions("sample,spectra,fraction\nA,a.mzML,\nB,b.mzML,2\n"), ["1", "2"])

    def test_no_fraction_column_is_fraction_1(self):
        self.assertEqual(self.fractions("sample,spectra\nA,a.mzML\n"), ["1"])


class TestAssayName(unittest.TestCase):
    """assay name: one per MS run; source name + assay name + comment[label] unique (SDRF-Proteomics row uniqueness)."""

    def sdrf(self, samplesheet):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(samplesheet)
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return list(csv.DictReader(fh, delimiter="\t"))

    def assert_rows_unique(self, rows):
        keys = [(r["source name"], r["assay name"], r["comment[label]"]) for r in rows]
        self.assertEqual(len(keys), len(set(keys)), keys)

    def test_one_file_per_sample_keeps_the_sample_name(self):
        rows = self.sdrf("sample,spectra,condition\nA,a.mzML,ctrl\nB,b.mzML,trt\n")
        self.assertEqual([r["assay name"] for r in rows], ["A", "B"])

    def test_fractions_get_one_assay_name_each(self):
        sheet = "sample,spectra,fraction\nA,/d/A_f1.mzML,1\nA,/d/A_f2.raw.gz,2\nB,b.mzML,1\n"
        rows = self.sdrf(sheet)
        self.assertEqual([r["assay name"] for r in rows], ["A_f1", "A_f2", "B"])
        self.assert_rows_unique(rows)

    def test_injections_get_one_assay_name_each(self):
        rows = self.sdrf("sample,spectra,condition\nA,a1.mzML,ctrl\nA,a2.mzML,\n")
        self.assertEqual([r["assay name"] for r in rows], ["a1", "a2"])
        self.assert_rows_unique(rows)

    def test_channels_of_one_file_share_one_assay(self):
        # TMT: one row per channel, each its own label; source name + assay name + label is already unique
        sheet = "sample,spectra,label\nS1,plex1.mzML,TMT126\nS2,plex1.mzML,TMT127N\n"
        rows = self.sdrf(sheet)
        self.assertEqual([r["source name"] for r in rows], ["S1", "S2"])
        self.assertEqual([r["assay name"] for r in rows], ["plex1", "plex1"])
        self.assert_rows_unique(rows)

    def test_fractionated_tmt_keeps_one_assay_per_file(self):
        rows = self.sdrf(
            "sample,spectra,label,fraction\n"
            "A,plex.1.d.tar.gz,TMT126,1\nB,plex.1.d.tar.gz,TMT127N,1\n"
            "A,plex.2.raw,TMT126,2\nB,plex.2.raw,TMT127N,2\n"
        )
        self.assertEqual([row["assay name"] for row in rows], ["plex.1", "plex.1", "plex.2", "plex.2"])
        self.assert_rows_unique(rows)

    def test_single_sample_name_cannot_shadow_another_run(self):
        data = ["A,run.1.mzML", "A,run.2.mzML", "run.1,other.mzML"]
        for order in (data, data[::-1]):
            rows = self.sdrf("sample,spectra\n" + "\n".join(order) + "\n")
            self.assertEqual({r["assay name"] for r in rows}, {"run.1", "run.2", "other"})

    def test_identical_sample_assay_and_label_are_rejected(self):
        with self.assertRaisesRegex(SystemExit, "sample, assay and label"):
            self.sdrf("sample,spectra,label\nA,p.raw,TMT126\nA,p.raw,TMT126\n")


class TestDataFile(unittest.TestCase):
    """comment[data file] is the decompressed run file (what DIA-NN / FragPipe and qpx name the run)."""

    # assets/schema_input.json spectra pattern: format and optional archive suffix
    FORMATS = ["raw", "RAW", "mzML", "mzXML", "mgf", "mzBIN", "d", "dia"]
    ARCHIVES = ["", ".gz", ".tar", ".tar.gz", ".zip"]

    def columns(self, spectra: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(f"sample,spectra,condition\nA,{spectra},c1\n")
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return next(csv.DictReader(fh, delimiter="\t"))

    def test_every_schema_combination_names_the_decompressed_file(self):
        import qpx_export_lib

        for fmt in self.FORMATS:
            for archive in self.ARCHIVES:
                with self.subTest(fmt=fmt, archive=archive):
                    row = self.columns(f"s3://bucket/run/sample.{fmt}{archive}")
                    self.assertEqual(row["comment[data file]"], f"sample.{fmt}")
                    self.assertEqual(row["comment[file uri]"], f"s3://bucket/run/sample.{fmt}{archive}")
                    # the qpx export's run of the SDRF row is the run the search engine reports
                    expected = "sample" if fmt.lower() in ("raw", "mzml", "mzxml", "mgf", "d", "dia") else f"sample.{fmt}"
                    self.assertEqual(qpx_export_lib.run_file_stem(row["comment[data file]"]), expected)


class TestTechnicalReplicate(unittest.TestCase):
    """Only explicit technical replicate numbers appear in the samplesheet SDRF."""

    def technical_replicates(self, samplesheet):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(samplesheet)
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                header, *rows = csv.reader(fh, delimiter="\t")
                self.assertTrue(all(len(row) == len(header) for row in rows))
                self.assertEqual([row[header.index("comment[fraction identifier]")] for row in rows],
                                 [r.get("fraction") or "1" for r in csv.DictReader(samplesheet.splitlines())])
                if "comment[technical replicate]" not in header:
                    return None
                return [row[header.index("comment[technical replicate]")] for row in rows]

    def test_one_file_per_sample_without_a_replicate_column(self):
        self.assertIsNone(self.technical_replicates("sample,spectra\nA,a.mzML\nB,b.mzML\n"))

    def test_injections_of_one_sample_are_not_numbered_automatically(self):
        sheet = "sample,spectra,condition\nA,a1.mzML,ctrl\nB,b1.mzML,trt\nA,a2.mzML,ctrl\nA,a3.mzML,ctrl\n"
        self.assertIsNone(self.technical_replicates(sheet))

    def test_fractions_with_blank_technical_replicates_omit_the_column(self):
        sheet = "sample,spectra,fraction,technical_replicate\nA,a_f1.mzML,1,\nA,a_f2.mzML,2,\n"
        self.assertIsNone(self.technical_replicates(sheet))

    def test_injections_of_a_fractionated_sample_keep_explicit_numbers(self):
        sheet = (
            "sample,spectra,fraction,technical_replicate\n"
            "A,a_f1_r2.mzML,1,2\nA,a_f2_r1.mzML,2,1\nA,a_f1_r1.mzML,,1\nA,a_f2_r2.mzML,2,2\n"
        )
        self.assertEqual(self.technical_replicates(sheet), ["2", "1", "1", "2"])

    def test_channels_of_one_file_do_not_imply_technical_replicates(self):
        sheet = "sample,spectra,label\nS1,plex1.mzML,TMT126\nS2,plex1.mzML,TMT127N\n"
        self.assertIsNone(self.technical_replicates(sheet))


class TestModifications(unittest.TestCase):
    """--fixed_mods / --variable_mods are comma-separated: one comment[modification parameters] column each."""

    def mod_columns(self, fixed_mods, variable_mods):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text("sample,spectra\nA,a.mzML\n")
            out = Path(tmp) / "out.sdrf.tsv"
            params = {"organism": "Homo sapiens", "fixed_mods": fixed_mods, "variable_mods": variable_mods}
            gs.generate_sdrf(str(sheet), params, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                header, row = list(csv.reader(fh, delimiter="\t"))
            self.assertEqual(len(header), len(row))
            return [cell for name, cell in zip(header, row) if name == "comment[modification parameters]"]

    def test_comma_separated_mods_get_one_column_each(self):
        # conf/variants/diaphos.config
        self.assertEqual(
            self.mod_columns("Carbamidomethyl (C)", "Oxidation (M),Phospho (S),Phospho (T),Phospho (Y)"),
            [
                "NT=Carbamidomethyl (C);MT=fixed",
                "NT=Oxidation (M);MT=variable",
                "NT=Phospho (S);MT=variable",
                "NT=Phospho (T);MT=variable",
                "NT=Phospho (Y);MT=variable",
            ],
        )

    def test_one_mod_each_keeps_one_fixed_and_one_variable_column(self):
        self.assertEqual(
            self.mod_columns("Carbamidomethyl (C)", "Oxidation (M)"),
            ["NT=Carbamidomethyl (C);MT=fixed", "NT=Oxidation (M);MT=variable"],
        )

    def test_no_mods_leave_the_fixed_and_variable_columns_empty(self):
        # the pipeline default: no --fixed_mods, --variable_mods 'Oxidation (M)'
        self.assertEqual(self.mod_columns("", "Oxidation (M)"), ["", "NT=Oxidation (M);MT=variable"])
        self.assertEqual(self.mod_columns("", ""), ["", ""])
        self.assertEqual(self.mod_columns(None, " , "), ["", ""])


class TestReplicate(unittest.TestCase):
    """characteristics[biological replicate]: the samplesheet bioreplicate, else one number per sample."""

    def replicates(self, samplesheet):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(samplesheet)
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens"}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return [r["characteristics[biological replicate]"] for r in csv.DictReader(fh, delimiter="\t")]

    def test_fractions_of_one_sample_share_its_replicate(self):
        sheet = "sample,spectra,condition,fraction\nA,a1.mzML,ctrl,1\nA,a2.mzML,ctrl,2\nB,b1.mzML,ctrl,1\nB,b2.mzML,ctrl,2\n"
        self.assertEqual(self.replicates(sheet), ["1", "1", "2", "2"])

    def test_one_row_per_sample_counts_samples_within_each_condition(self):
        sheet = "sample,spectra,condition\nA,a.mzML,ctrl\nB,b.mzML,ctrl\nC,c.mzML,trt\n"
        self.assertEqual(self.replicates(sheet), ["1", "2", "1"])

    def test_no_condition_or_bioreplicate_column_counts_samples(self):
        self.assertEqual(self.replicates("sample,spectra\nA,a.mzML\nB,b.mzML\n"), ["1", "2"])

    def test_given_bioreplicate_is_written_as_an_integer(self):
        sheet = "sample,spectra,condition,bioreplicate\nA,a.mzML,ctrl,3\nB,b.mzML,trt,01\n"
        self.assertEqual(self.replicates(sheet), ["3", "1"])

    def test_blank_samples_are_numbered_after_the_largest_given_value_of_their_condition(self):
        sheet = (
            "sample,spectra,condition,bioreplicate\n"
            "A,a.mzML,ctrl,2\nB,b.mzML,ctrl,\nC,c.mzML,ctrl,\nD,d.mzML,trt,\n"
        )
        self.assertEqual(self.replicates(sheet), ["2", "3", "4", "1"])

    def test_zero_is_a_given_value(self):
        sheet = "sample,spectra,condition,bioreplicate\nA,a.mzML,ctrl,0\nB,b.mzML,ctrl,\n"
        self.assertEqual(self.replicates(sheet), ["0", "1"])

    def test_blank_row_takes_the_value_its_sample_gives(self):
        sheet = (
            "sample,spectra,condition,fraction,bioreplicate\n"
            "A,a1.mzML,ctrl,1,5\nA,a2.mzML,ctrl,2,\nB,b1.mzML,ctrl,1,\n"
        )
        self.assertEqual(self.replicates(sheet), ["5", "5", "6"])

    def test_blank_condition_row_counts_in_its_sample_condition(self):
        sheet = "sample,spectra,condition,fraction\nX,x.mzML,ctrl,1\nA,a1.mzML,ctrl,1\nA,a2.mzML,,2\n"
        self.assertEqual(self.replicates(sheet), ["1", "2", "2"])

    def test_rows_of_one_sample_keep_their_own_given_values(self):
        # FragPipe bioreplicate is per LC-MS file
        sheet = "sample,spectra,condition,bioreplicate\nA,a1.mzML,ctrl,1\nA,a2.mzML,ctrl,2\n"
        self.assertEqual(self.replicates(sheet), ["1", "2"])


class TestCondition(unittest.TestCase):
    """factor value[condition]: the samplesheet condition, the SDRF's one experimental factor."""

    def sdrf(self, samplesheet, **params):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text(samplesheet)
            out = Path(tmp) / "out.sdrf.tsv"
            gs.generate_sdrf(str(sheet), {"organism": "Homo sapiens", **params}, str(out), str(FIXTURES / "test.fasta"))
            with open(out, newline="") as fh:
                return list(csv.reader(fh, delimiter="\t"))

    def conditions(self, samplesheet, **params):
        header, *rows = self.sdrf(samplesheet, **params)
        self.assertEqual(header.count("factor value[condition]"), 1)
        column = header.index("factor value[condition]")
        return [row[column] for row in rows]

    def test_factor_value_is_the_last_column(self):
        header, *rows = self.sdrf("sample,spectra,condition\nA,a.mzML,ctrl\n")
        self.assertEqual(header[-1], "factor value[condition]")
        self.assertTrue(all(len(row) == len(header) for row in rows))

    def test_given_condition_is_written_as_is(self):
        sheet = "sample,spectra,condition\nA,a.mzML,ctrl\nB,b.mzML,10uM\nC,c.mzML,T\n"
        self.assertEqual(self.conditions(sheet), ["ctrl", "10uM", "T"])

    def test_blank_condition_is_the_sample_name(self):
        # parseSamplesheet fills a blank condition with the sample name
        self.assertEqual(self.conditions("sample,spectra,condition\nA,a.mzML,\nB,b.mzML,trt\n"), ["A", "trt"])
        self.assertEqual(self.conditions("sample,spectra\nA,a.mzML\nB,b.mzML\n"), ["A", "B"])

    def test_only_diann_inherits_a_condition_from_another_run(self):
        sheet = "sample,spectra,condition,fraction\nA,a1.mzML,,1\nA,a2.mzML,ctrl,2\n"
        self.assertEqual(self.conditions(sheet, per_sample_design=True), ["ctrl", "ctrl"])
        self.assertEqual(self.conditions(sheet), ["A", "ctrl"])

    def test_tmt_keeps_the_condition_for_each_channel(self):
        sheet = "sample,spectra,label,condition\nA,plex.raw,TMT126,ctrl\nB,plex.raw,TMT127N,trt\nC,plex.raw,TMT127C,\n"
        self.assertEqual(self.conditions(sheet), ["ctrl", "trt", "C"])
