# QPXFRAGPIPE

FragPipe label-free (IonQuant) results to a QPX Parquet dataset, `.h5mu` and proteins `.h5ad`.

## Description

QPXFRAGPIPE runs three steps. A failure at any step stops the task.

1. `qpx_export.py --engine fragpipe --precheck` checks for MaxLFQ and Total intensity columns for every experiment (G3). Without them, `qpxc` can silently omit the protein data.
2. `qpxc convert fragpipe` writes the QPX Parquet dataset in `qpx_output/`.
3. `qpx_export.py --engine fragpipe` validates the dataset and writes MuData (`precursors` and `proteins`) and AnnData (`proteins`). Missing values are NaN.

The summary records checks G1–G11 and G16. G16 fails the export if more than one source row represents the same run and feature.

Runs map to IonQuant experiments through FragPipe's `experiment_annotation.tsv`, which both `--fragpipe_mode pipeline` (IONQUANT) and `headless` (FragPipe's `results/`) write.

## Inputs

| Channel               | Type     | Description                                                                            |
| --------------------- | -------- | -------------------------------------------------------------------------------------- |
| meta                  | val(map) | Aggregate metadata map (`meta.id` is the output prefix)                                |
| combined_protein      | path     | IonQuant `combined_protein.tsv`                                                        |
| combined_ion          | path     | IonQuant `combined_ion.tsv`                                                            |
| experiment_annotation | path     | FragPipe `experiment_annotation.tsv` (file, sample, sample_name, condition, replicate) |
| sdrf                  | path     | SDRF of the run (`sdrf/samplesheet.sdrf.tsv`: expected run set and `obs` metadata)     |

## Outputs

| Channel                                         | Type              | Description                                                   |
| ----------------------------------------------- | ----------------- | ------------------------------------------------------------- |
| qpx_dataset                                     | tuple(meta, path) | QPX Parquet dataset (`qpx_output/*`)                          |
| h5mu                                            | tuple(meta, path) | `${prefix}.h5mu`: MuData with `precursors` and `proteins`     |
| h5ad                                            | tuple(meta, path) | `${prefix}.proteins.h5ad`: AnnData of the `proteins` modality |
| summary                                         | tuple(meta, path) | `${prefix}.summary.tsv`: sorted key/value summary             |
| versions_qpx, versions_anndata, versions_mudata | topic: versions   | qpx, anndata and mudata versions                              |

## Parameters

| Parameter  | Default      | Description                                      |
| ---------- | ------------ | ------------------------------------------------ |
| ext.args   | ''           | Additional arguments for `qpxc convert fragpipe` |
| ext.prefix | `${meta.id}` | Output prefix (`fragpipe`)                       |

## Container

`quay.io/biocontainers/qpx:1.1.5--pyhdfd78af_0`

## Usage

In `workflows/fragpipe.nf`, the pipeline selects QPXFRAGPIPE when IonQuant runs without TMT-Integrator.
Before the search, it checks that `ionquant.maxlfq` is enabled and the samplesheet has at least three distinct combinations of experiment and biological replicate.
The pipeline skips this export for `--skip_qpx_export` or `--tmt_mode labelcheck`. See [qpx output files](../output.md#qpx-export) for the contents of `qpx/`.

## References

- [qpx](https://github.com/bigbio/qpx)
- [IonQuant](https://ionquant.nesvilab.org/)
- [MuData](https://mudata.readthedocs.io/), [AnnData](https://anndata.readthedocs.io/)
