# DECOMPRESS

Unpack a compressed LC-MS input for the DIA-NN workflow.

## Description

DECOMPRESS removes the archive suffix to determine the expected output name. For example, `X.mzML.gz` yields `X.mzML` and `X.d.tar.gz` yields `X.d`.
If the expected path exists after extraction, the module uses it directly.
Otherwise, it searches the extracted files for a Bruker `.d` directory, including directories nested under the original upload path.
It moves a single match to the expected path and fails if it finds zero or multiple matches.

The first attempt stages inputs as hard links. Retries use symlinks and then copies.
On AWS Batch the first attempt uses symlinks and retries use copies.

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

`FILE_PREPARATION` (`subworkflows/local/file_preparation/main.nf`) sends compressed `spectra` inputs through DECOMPRESS.
It combines the extracted files with uncompressed inputs before routing `.raw`, `.mzML`, `.d` and `.dia` files by format.

## References

- [GNU tar](https://www.gnu.org/software/tar/)
- [GNU gzip](https://www.gnu.org/software/gzip/)
