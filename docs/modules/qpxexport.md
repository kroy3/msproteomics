# QPXEXPORT

`.h5mu` and proteins `.h5ad` from the DIA-NN QPX Parquet dataset.

## Description

QPXEXPORT runs `bin/qpx_export.py --engine diann` on the QPX Parquet dataset from `QPX_DIANN`.
The script checks the modalities, matches observations to SDRF runs and verifies protein values against `pg_matrix.tsv`.
It reads the matrix false discovery rate (FDR) from the DIA-NN log and uses it to filter precursors. If the log gives no matrix FDR, the task fails with G20.
The summary records checks G1, G2, G4–G10, G16, G17 and G20.

The MuData file contains the `precursors` and `proteins` modalities. The AnnData file contains only `proteins`.
Both store missing values as NaN in dense float32 matrices.

## Inputs

| Channel     | Type     | Description                                                                |
| ----------- | -------- | -------------------------------------------------------------------------- |
| meta        | val(map) | Metadata map (`meta.id` is the dataset prefix, the qpxc `--output-prefix`) |
| qpx_dataset | path     | QPX Parquet files of the dataset (staged in `qpx_output/`)                 |
| pg_matrix   | path     | DIA-NN protein-group matrix (`pg_matrix.tsv`)                              |
| diann_log   | path     | DIA-NN log of the final quantification (the matrix FDR it applied)         |
| sdrf        | path     | SDRF of the run (run set and `obs` metadata)                               |

## Outputs

| Channel                                         | Type              | Description                                                   |
| ----------------------------------------------- | ----------------- | ------------------------------------------------------------- |
| h5mu                                            | tuple(meta, path) | `${prefix}.h5mu`: MuData with `precursors` and `proteins`     |
| h5ad                                            | tuple(meta, path) | `${prefix}.proteins.h5ad`: AnnData of the `proteins` modality |
| summary                                         | tuple(meta, path) | `${prefix}.summary.tsv`: key/value summary and counts         |
| versions_qpx, versions_anndata, versions_mudata | topic: versions   | qpx, anndata and mudata versions                              |

## Parameters

| Parameter  | Default      | Description                                                                              |
| ---------- | ------------ | ---------------------------------------------------------------------------------------- |
| ext.args   | ''           | Additional arguments for `qpx_export.py`                                                 |
| ext.prefix | `${meta.id}` | Prefix of the dataset it reads and of its outputs (`diann`, the prefix QPX_DIANN writes) |

## Container

`quay.io/biocontainers/qpx:1.1.5--pyhdfd78af_0`

## Usage

Used in the DIA workflow (`workflows/diann.nf`, `--mode diann`) unless `--skip_qpx_export`. Outputs are published in `qpx/` (see [Output](../output.md#qpx-export)).

## References

- [qpx](https://github.com/bigbio/qpx)
- [MuData](https://mudata.readthedocs.io/), [AnnData](https://anndata.readthedocs.io/)
