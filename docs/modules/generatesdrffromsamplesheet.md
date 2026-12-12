# GENERATESDRFFROMSAMPLESHEET

Convert a samplesheet CSV to SDRF (Sample and Data Relationship Format) TSV.

## Description

GENERATESDRFFROMSAMPLESHEET converts a simple CSV samplesheet into an SDRF-proteomics TSV file using the `generate_sdrf.py` script.
It takes pipeline parameters as a JSON string to populate SDRF columns including organism, enzyme, modifications, and other experiment-level metadata.
The samplesheet `condition` is the SDRF's experimental factor, `factor value[condition]` (blank: the sample name).
Used at the entry point of the main workflow when the user provides a samplesheet instead of a pre-built SDRF file.

## Inputs

| Channel     | Type        | Description                                                                                                 |
| ----------- | ----------- | ----------------------------------------------------------------------------------------------------------- |
| samplesheet | path        | Input samplesheet CSV with columns: sample, spectra, condition (and optional label, fraction, bioreplicate) |
| params_json | val(string) | Pipeline parameters as JSON string containing experiment-level parameters                                   |
| database    | path        | Searched protein FASTA (organism guess when the organism is empty)                                          |

## Outputs

| Channel         | Type  | Description                                   |
| --------------- | ----- | --------------------------------------------- |
| sdrf            | path  | Generated SDRF-proteomics file (`*.sdrf.tsv`) |
| versions_python | tuple | Python version (topic: `versions`)            |

## Parameters

| Parameter | Default | Description                                                         |
| --------- | ------- | ------------------------------------------------------------------- |
| ext.args  | ''      | Additional CLI arguments appended to the `generate_sdrf.py` command |

## Container

`community.wave.seqera.io/library/python:3.12.13--27a817c2c0890658`

## Usage

Used in `workflows/diann.nf` and `workflows/fragpipe.nf` to write the bookkeeping SDRF (`sdrf/samplesheet.sdrf.tsv`), which the qpx export reads.
This enables users to provide a simple CSV format instead of the full SDRF specification.

## References

- [SDRF-Proteomics specification](https://github.com/bigbio/proteomics-sample-metadata)
- [Python](https://www.python.org)
