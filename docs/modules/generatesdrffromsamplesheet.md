# GENERATESDRFFROMSAMPLESHEET

Convert a samplesheet CSV to SDRF (Sample and Data Relationship Format) TSV.

## Description

GENERATESDRFFROMSAMPLESHEET converts a simple CSV samplesheet into an SDRF-proteomics TSV file using the `generate_sdrf.py` script.
It takes pipeline parameters as a JSON string to populate SDRF columns including organism, enzyme, modifications, and other experiment-level metadata.
The last column, `factor value[condition]`, contains the samplesheet condition.
When `per_sample_design` is true (DIA-NN), a blank inherits the condition from other rows of the same sample.
Otherwise, or when the sample has no condition, a blank takes the sample name.

## Inputs

| Channel     | Type        | Description                                                                                                          |
| ----------- | ----------- | -------------------------------------------------------------------------------------------------------------------- |
| samplesheet | path        | CSV with `sample`, `spectra` and optional `condition`, `label`, `fraction`, `bioreplicate` and `technical_replicate` |
| params_json | val(string) | JSON with experiment settings and optional `acquisition_by_file` methods keyed by the original filename              |
| database    | path        | Searched FASTA for organism inference when the JSON `organism` value is empty                                        |

## Outputs

The module includes `comment[technical replicate]` only if `technical_replicate` contains a positive integer on every row.
Omit the input column or leave it entirely blank to omit this field from the SDRF. A partially filled column fails validation.

| Channel         | Type  | Description                                                        |
| --------------- | ----- | ------------------------------------------------------------------ |
| sdrf            | path  | Generated SDRF-proteomics file (`*.sdrf.tsv`)                      |
| versions_python | tuple | Process name, tool name and Python version on the `versions` topic |

## Parameters

| Parameter | Default | Description                                                         |
| --------- | ------- | ------------------------------------------------------------------- |
| ext.args  | ''      | Additional CLI arguments appended to the `generate_sdrf.py` command |

## Container

`community.wave.seqera.io/library/python:3.12.13--27a817c2c0890658`

## Usage

`workflows/diann.nf` and `workflows/fragpipe.nf` publish `sdrf/samplesheet.sdrf.tsv`.
The DIA-NN and FragPipe LFQ qpx exports use the file for run metadata. The TMT export uses the channel annotation.

## References

- [SDRF-Proteomics specification](https://github.com/bigbio/proteomics-sample-metadata)
- [Python](https://www.python.org)
