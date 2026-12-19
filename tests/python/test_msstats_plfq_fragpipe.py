"""bin/msstats_plfq.R on FragPipe's label-free MSstats.csv (--mode fragpipe --fragpipe_msstats).

IonQuant's MSstats.csv has the MSstats columns without Fraction, with FragmentIon and ProductCharge NA and
missing intensities NA. The script reads it with OpenMStoMSstatsFormat, as diann2mztab's msstats_in.csv;
these tests check that this gives MSstats' own FragPipe result (FragPipetoMSstatsFormat) on the FragPipe
example MSstatsConvert ships, and the expected fold changes on a generated MSstats.csv.

They run MSstats and are skipped unless Rscript with MSstats is installed (the python-tests CI job has
no MSstats; the MSSTATSLFQ container has it).
"""

import csv
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "msstats_plfq.R"

# IonQuant's MSstats.csv header (the FragPipe example of MSstatsConvert, tinytest/raw_data/FragPipe)
FRAGPIPE_HEADER = [
    "ProteinName", "PeptideSequence", "PrecursorCharge", "FragmentIon", "ProductCharge",
    "IsotopeLabelType", "Condition", "BioReplicate", "Run", "Intensity",
]


def has_msstats():
    if not shutil.which("Rscript"):
        return False
    probe = subprocess.run(
        ["Rscript", "--vanilla", "-e", 'quit(status = !requireNamespace("MSstats", quietly = TRUE))'],
        capture_output=True,
    )
    return probe.returncode == 0


requires_msstats = unittest.skipUnless(has_msstats(), "Rscript with MSstats not installed")

# Path of MSstatsConvert's FragPipe example, "" when the package does not ship it
EXAMPLE_PATH = r"""
cat(system.file("tinytest/raw_data/FragPipe/fragpipe_input.csv", package = "MSstatsConvert"))
"""

# MSstats' own FragPipe route on the same input and options as the script's defaults (top3, TMP, pairwise):
# writes Protein, log2FC and pvalue of IDHmut-IDHwt to the CSV of argument 2
REFERENCE = r"""
suppressMessages(library(MSstats))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[1], colClasses = c(Condition = "character"))
q <- FragPipetoMSstatsFormat(d, removeProtein_with1Feature = FALSE, removeFewMeasurements = TRUE,
                             use_log_file = FALSE, verbose = FALSE)
p <- dataProcess(q, censoredInt = "NA", featureSubset = "top3", summaryMethod = "TMP",
                 use_log_file = FALSE, verbose = FALSE)
m <- matrix(c(1, -1), nrow = 1, dimnames = list("IDHmut-IDHwt", c("IDHmut", "IDHwt")))
g <- groupComparison(m, p, use_log_file = FALSE, verbose = FALSE)$ComparisonResult
write.csv(g[, c("Protein", "log2FC", "pvalue")], a[2], row.names = FALSE)
"""


def run_script(workdir, msstats_csv, contrasts="pairwise"):
    """msstats_plfq.R with the pipeline's default MSstats options; returns the comparisons as dicts."""
    result = subprocess.run(
        ["Rscript", str(SCRIPT), str(msstats_csv), contrasts, "", "false", "true", "top3", "TMP", "MSstats", "0.05"],
        cwd=workdir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    with open(Path(workdir) / "MSstats_comparisons.csv") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_fragpipe_msstats(path, fold_changes, n_proteins=40, n_peptides=4, runs_per_condition=3, seed=7):
    """An MSstats.csv in IonQuant's layout: conditions A and B, one BioReplicate per run, precursor
    intensities with a fold change B/A of fold_changes[protein] (1 otherwise). The last peptide of each
    protein is near the detection limit and missing (NA) in about a third of the runs: left-censored, as
    MSstats models NA with censoredInt = "NA"."""
    rng = random.Random(seed)
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FRAGPIPE_HEADER)
        for p in range(1, n_proteins + 1):
            protein = f"sp|P{p:05d}|PROT{p}_HUMAN"
            for k in range(n_peptides):
                peptide = f"PEPTIDE{p:02d}{'ACDEFGHIK'[k]}K"
                low = k == n_peptides - 1
                base = rng.uniform(2e4, 4e4) if low else rng.uniform(1e6, 1e7)
                for c, condition in enumerate(["A", "B"]):
                    for r in range(runs_per_condition):
                        replicate = c * runs_per_condition + r + 1
                        level = base * (fold_changes.get(protein, 1.0) if condition == "B" else 1.0)
                        value = "NA" if low and rng.random() < 0.33 else f"{level * rng.lognormvariate(0, 0.1):.1f}"
                        writer.writerow([protein, peptide, 2, "NA", "NA", "L", condition, replicate,
                                         f"sample_{condition}_{r + 1}", value])


@requires_msstats
class TestFragpipeMsstatsCsv(unittest.TestCase):
    def test_example_matches_msstats_fragpipe_converter(self):
        """MSstatsConvert's FragPipe example: the script's log2FC and p-values are MSstats' FragPipe route's."""
        example = subprocess.run(["Rscript", "--vanilla", "-e", EXAMPLE_PATH], capture_output=True, text=True).stdout.strip()
        if not example:
            self.skipTest("MSstatsConvert ships no FragPipe example")
        with tempfile.TemporaryDirectory() as tmp:
            msstats_csv = Path(tmp) / "MSstats.csv"
            shutil.copy(example, msstats_csv)
            script_rows = {row["Protein"]: row for row in run_script(tmp, msstats_csv)}
            reference_csv = Path(tmp) / "reference.csv"
            subprocess.run(
                ["Rscript", "--vanilla", "-e", REFERENCE, str(msstats_csv), str(reference_csv)], capture_output=True, check=True
            )
            with open(reference_csv) as handle:
                reference_rows = list(csv.DictReader(handle))
        self.assertTrue(reference_rows)
        self.assertEqual({row["Protein"] for row in reference_rows}, set(script_rows))
        for row in reference_rows:
            with self.subTest(protein=row["Protein"]):
                self.assertEqual(script_rows[row["Protein"]]["Label"], "IDHmut-IDHwt")
                self.assertAlmostEqual(float(script_rows[row["Protein"]]["log2FC"]), float(row["log2FC"]), places=10)
                self.assertAlmostEqual(float(script_rows[row["Protein"]]["pvalue"]), float(row["pvalue"]), places=10)

    def test_generated_msstats_csv_recovers_fold_changes(self):
        """The 3 proteins with a 4-fold increase in B have the 3 largest log2FC B-A, each near 2 and significant;
        the 37 unchanged proteins stay near 0 (their spread is the generated noise)."""
        changed = {f"sp|P{p:05d}|PROT{p}_HUMAN": 4.0 for p in (1, 2, 3)}
        with tempfile.TemporaryDirectory() as tmp:
            msstats_csv = Path(tmp) / "MSstats.csv"
            write_fragpipe_msstats(msstats_csv, changed)
            rows = run_script(tmp, msstats_csv, contrasts="B-A")
        self.assertEqual(len(rows), 40)
        self.assertEqual({row["Label"] for row in rows}, {"B-A"})
        by_fold_change = sorted(rows, key=lambda row: float(row["log2FC"]), reverse=True)
        self.assertEqual({row["Protein"] for row in by_fold_change[:3]}, set(changed))
        for row in by_fold_change[:3]:
            with self.subTest(protein=row["Protein"]):
                self.assertAlmostEqual(float(row["log2FC"]), 2.0, delta=0.35)
                self.assertLess(float(row["adj.pvalue"]), 0.05)
        unchanged = sorted(abs(float(row["log2FC"])) for row in by_fold_change[3:])
        self.assertLess(unchanged[len(unchanged) // 2], 0.2)
        self.assertLess(unchanged[-1], 0.6)


if __name__ == "__main__":
    unittest.main()
