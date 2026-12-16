# TMTANNDATA

TMT-Integrator abundance reports to `.h5mu` and `.h5ad`.

## Description

TMTANNDATA runs `bin/tmt_to_anndata.py` on the `abundance_<level>_<norm>.tsv` files in the main TMT-Integrator report directory.
Before writing output, the script validates the reports, sample annotations and configuration (G4, G8, G9, G12–G15 and G19).
G19 requires exactly one `log2transformed` entry in `tmt-integrator-conf.yml`, with a value of `true` or `false`.
The `None`, `MD` and `GN` reports follow that setting. SL+IRS sample abundances are always log2-like.

Each MuData file represents one normalization and contains one modality per available level (`gene`, `protein`, `peptide`, `single_site` or `multi_site`).
The script also writes an AnnData file for each level and normalization. Observations use the annotation's `sample_name`.

## Inputs

| Channel    | Type     | Description                                                                       |
| ---------- | -------- | --------------------------------------------------------------------------------- |
| meta       | val(map) | Aggregate metadata map (`meta.id` is the output prefix)                           |
| abundance  | path     | TMT-Integrator `abundance_<level>_<norm>.tsv` files                               |
| annotation | path     | Multi-plex TMT annotation (`plex channel sample sample_name condition replicate`) |
| tmt_config | path     | The `tmt-integrator-conf.yml` TMT-Integrator ran with                             |

## Outputs

| Channel                           | Type              | Description                                                             |
| --------------------------------- | ----------------- | ----------------------------------------------------------------------- |
| h5mu                              | tuple(meta, path) | `${prefix}.tmt_<norm>.h5mu`: one MuData per normalization               |
| h5ad                              | tuple(meta, path) | `${prefix}.tmt_<modality>_<norm>.h5ad`: one per level and normalization |
| summary                           | tuple(meta, path) | `${prefix}.tmt.summary.tsv`: sorted key/value summary                   |
| versions_anndata, versions_mudata | topic: versions   | anndata and mudata versions                                             |

## Parameters

| Parameter  | Default      | Description                                  |
| ---------- | ------------ | -------------------------------------------- |
| ext.args   | ''           | Additional arguments for `tmt_to_anndata.py` |
| ext.prefix | `${meta.id}` | Output prefix (`fragpipe`)                   |

## Container

`quay.io/biocontainers/qpx:1.1.5--pyhdfd78af_0`

## Usage

In `workflows/fragpipe.nf`, TMT-Integrator takes precedence over IonQuant when both run.
The pipeline exports the main `tmt-report/` directory and excludes FPOP's additional `tmt-report-unmod/`.
It skips this export for `--skip_qpx_export` or `--tmt_mode labelcheck`. See [qpx output files](../output.md#qpx-export) for the contents of `qpx/`.

## References

- [TMT-Integrator](https://tmt-integrator.nesvilab.org/)
- [MuData](https://mudata.readthedocs.io/), [AnnData](https://anndata.readthedocs.io/)
