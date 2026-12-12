# DECOMPRESS

Decompress an archived LC-MS file: a `.gz`, `.tar`, `.tar.gz` or `.zip` of an mzML, Thermo `.raw` or Bruker `.d`.

## Description

DECOMPRESS unpacks the samplesheet's compressed `spectra` files in the DIA workflow (`FILE_PREPARATION`): the output is named after the archive without its suffix (`X.mzML.gz` gives `X.mzML`, `X.raw.zip` gives `X.raw`, `X.d.tar.gz` gives `X.d`).
A Bruker archive may hold the `.d` directory under another name or below other directories (as PRIDE archives keep the uploader's path); the one `.d` directory found is renamed to the expected name, and the task fails if there is none or more than one.
Inputs are staged as hard links, then symlinks, then copies on the retries (symlink, then copy, on AWS Batch).

## Inputs

| Channel         | Type     | Description                                                |
| --------------- | -------- | ---------------------------------------------------------- |
| meta            | val(map) | Sample metadata map (`meta.id` names the log)              |
| compressed_file | path     | Compressed archive file (`.tar.gz`, `.gz`, `.tar`, `.zip`) |

## Outputs

| Channel                                       | Type                          | Description                                      |
| --------------------------------------------- | ----------------------------- | ------------------------------------------------ |
| decompressed_files                            | tuple(meta, path)             | The decompressed file or Bruker `.d` directory   |
| log                                           | path                          | Decompression log (`<prefix>_decompression.log`) |
| versions_gunzip, versions_tar, versions_unzip | tuple(process, tool, version) | Tool versions (topic: `versions`)                |

## Parameters

| Parameter  | Default | Description                      |
| ---------- | ------- | -------------------------------- |
| ext.args   | ''      | Arguments passed to the tool     |
| ext.prefix | meta.id | Override for the log file prefix |

## Container

`quay.io/biocontainers/mulled-v2-796b0610595ad1995b121d0b85375902097b78d4:a3a3220eb9ee55710d743438b2ab9092867c98c6-0`

## Usage

Used in the `FILE_PREPARATION` subworkflow (`subworkflows/local/file_preparation/main.nf`) to decompress Bruker `.d` archives before downstream processing.
Compressed files are branched and routed through DECOMPRESS, then mixed back with uncompressed files.

## References

- [GNU tar](https://www.gnu.org/software/tar/)
- [GNU gzip](https://www.gnu.org/software/gzip/)
