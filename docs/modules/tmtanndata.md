# TMTANNDATA

TMT-Integrator abundance reports to `.h5mu` and `.h5ad`.

## Description

TMTANNDATA runs `bin/tmt_to_anndata.py` on every `abundance_<level>_<norm>.tsv` that TMT-Integrator wrote.
Guards G4, G8, G9 and G12-G15 fail the task before anything is written.
It writes one MuData per normalization, with one modality per level (gene, protein, peptide, single-site, multi-site), and one AnnData per level and normalization.
Observations are the TMT samples (annotation `sample_name`). Whether a report is on the log2 scale follows the `log2transformed` setting of the `tmt-integrator-conf.yml` that TMT-Integrator ran with, except for SL+IRS reports, which are log2-like whatever the setting.

## Inputs

| Channel    | Type     | Description                                                                       |
| ---------- | -------- | --------------------------------------------------------------------------------- |
| meta       | val(map) | Aggregate metadata map (`meta.id` is the output prefix)                           |
| abundance  | path     | TMT-Integrator `abundance_<level>_<norm>.tsv` files                               |
| annotation | path     | Multi-plex TMT annotation (`plex channel sample sample_name condition replicate`) |
| tmt_config | path     | The `tmt-integrator-conf.yml` TMT-Integrator ran with                             |

## Outputs

| Channel                           | Type              | Description                                                          |
| --------------------------------- | ----------------- | -------------------------------------------------------------------- |
| h5mu                              | tuple(meta, path) | `${prefix}.tmt_<norm>.h5mu`: one MuData per normalization            |
| h5ad                              | tuple(meta, path) | `${prefix}.tmt_<level>_<norm>.h5ad`: one per level and normalization |
| summary                           | tuple(meta, path) | `${prefix}.tmt.summary.tsv`: sorted key/value summary                |
| versions_anndata, versions_mudata | topic: versions   | anndata and mudata versions                                          |

## Parameters

| Parameter  | Default      | Description                                  |
| ---------- | ------------ | -------------------------------------------- |
| ext.args   | ''           | Additional arguments for `tmt_to_anndata.py` |
| ext.prefix | `${meta.id}` | Output prefix (`fragpipe`)                   |

## Container

`quay.io/biocontainers/qpx:1.1.5--pyhdfd78af_0`

## Usage

Used in the FragPipe workflow (`workflows/fragpipe.nf`) when the `.workflow` runs TMT-Integrator, unless `--skip_qpx_export` or `--tmt_mode labelcheck` (`qpxFragpipeExport`). Only the main `tmt-report/` is exported, not FPOP's second (`tmt-report-unmod/`). Outputs are published in `qpx/` (see [Output](../output.md#qpx-export)).

## References

- [TMT-Integrator](https://tmt-integrator.nesvilab.org/)
- [MuData](https://mudata.readthedocs.io/), [AnnData](https://anndata.readthedocs.io/)
