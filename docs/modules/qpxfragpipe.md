# QPXFRAGPIPE

FragPipe label-free (IonQuant) results to a QPX Parquet dataset, `.h5mu` and proteins `.h5ad`.

## Description

QPXFRAGPIPE runs three steps and fails the task on any error:

1. `qpx_export.py --engine fragpipe --precheck`: guard G3, the MaxLFQ and Total intensity columns for every experiment. `qpxc` exits 0 but silently drops the protein view without them.
2. `qpxc convert fragpipe`: the QPX Parquet dataset in `qpx_output/`.
3. `qpx_export.py --engine fragpipe`: guards G1-G11, NaN for missing values, then the MuData (`precursors`, `proteins`) and the `proteins` AnnData.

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

Used in the FragPipe workflow (`workflows/fragpipe.nf`) when the `.workflow` runs IonQuant and not TMT-Integrator, unless `--skip_qpx_export` or `--tmt_mode labelcheck` (`qpxFragpipeExport`). The export needs `ionquant.maxlfq` on and at least 3 experiment+bioreplicate combinations, which is checked before the search. Outputs are published in `qpx/` (see [Output](../output.md#qpx-export)).

## References

- [qpx](https://github.com/bigbio/qpx)
- [IonQuant](https://ionquant.nesvilab.org/)
- [MuData](https://mudata.readthedocs.io/), [AnnData](https://anndata.readthedocs.io/)
