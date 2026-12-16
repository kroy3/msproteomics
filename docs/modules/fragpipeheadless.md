# FRAGPIPEHEADLESS

Run FragPipe in headless mode as a single all-in-one process.

## Description

FRAGPIPEHEADLESS runs FragPipe in one Nextflow task after the database check.
The pipeline converts Thermo `.raw` files to mzML before this step and passes Bruker `.d` directories through unchanged.
The task stages the LC-MS files in `raw_files/`, builds the manifest and any TMT annotations, and writes `run.workflow` with the staged FASTA path.
It passes the manifest and workflow to FragPipe with `--headless`.

## Inputs

| Channel         | Type | Description                                                                                    |
| --------------- | ---- | ---------------------------------------------------------------------------------------------- |
| raw_files       | path | LC-MS files staged under `raw_files/`                                                          |
| database        | path | FASTA database for the search                                                                  |
| workflow_text   | val  | Contents of the FragPipe `.workflow` file                                                      |
| manifest_rows   | val  | One row per file with filename, experiment, biological replicate, data type and FragPipe group |
| annotation_rows | val  | Group, channel and sample name per TMT channel, or `[]` for label-free runs                    |
| weights         | path | Percolator weights for second-pass `_sub.mzML` files, or `[]` if unused                        |

## Outputs

| Channel           | Type | Description                                            |
| ----------------- | ---- | ------------------------------------------------------ |
| all_results       | path | All FragPipe results under `results/**`                |
| combined_protein  | path | `results/combined_protein.tsv` when produced           |
| combined_peptide  | path | `results/combined_peptide.tsv` when produced           |
| combined_ion      | path | `results/combined_ion.tsv` when produced               |
| manifest          | path | `manifest.fp-manifest` passed to FragPipe              |
| annotations       | path | TMT annotation files under `raw_files/` when present   |
| uncalibrated_mzml | path | `*_uncalibrated.mzML` files when MSFragger writes them |
| versions          | path | `versions.yml` on the `versions` topic                 |

## Parameters

| Parameter              | Default                                           | Description                           |
| ---------------------- | ------------------------------------------------- | ------------------------------------- |
| ext.args               | `''`                                              | Extra FragPipe command-line options   |
| ext.fragpipe_tools_dir | `/fragpipe_bin/fragpipe-24.0/fragpipe-24.0/tools` | Tools directory in the licensed image |

The process uses `task.cpus` for `--threads` and 90% of task memory, rounded down to whole GB, for both `--ram` and the Java heap.

## Container

The licensed FragPipe image given with `--fragpipe_container`.

## Usage

With `--mode fragpipe --fragpipe_mode headless`, `workflows/fragpipe.nf` calls `FRAGPIPE_HEADLESS_WF` in `subworkflows/local/fragpipe_headless_wf/main.nf`.
The subworkflow passes the prepared database, LC-MS files and workflow settings to FRAGPIPEHEADLESS.

## References

- [FragPipe homepage](https://fragpipe.nesvilab.org/)
- [FragPipe tutorial](https://fragpipe.nesvilab.org/docs/tutorial_fragpipe.html)
