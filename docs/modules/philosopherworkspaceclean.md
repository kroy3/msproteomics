# PHILOSOPHERWORKSPACECLEAN

Remove the Philosopher workspace from a copy of a group's results.

## Description

After the last command that needs Philosopher, the module copies the group directory to `${prefix}/` and runs `philosopher workspace --clean --nocheck` there.
The task fails if the copy still contains `.meta` after cleanup. The upstream directory stays intact.

Groups with `meta.report_after_quant` set still need their workspace for reporting.
PHILOSOPHERREPORT cleans those groups after the report runs.

## Inputs

| Channel     | Type     | Description                                                                          |
| ----------- | -------- | ------------------------------------------------------------------------------------ |
| meta        | val(map) | Group metadata map (`meta.id` names the output directory)                            |
| results_dir | path     | The group's final Philosopher directory with its `.meta` workspace (Filter + Report) |

## Outputs

| Channel              | Type              | Description                                       |
| -------------------- | ----------------- | ------------------------------------------------- |
| results_dir          | tuple(meta, path) | `${prefix}/`: the group directory without `.meta` |
| versions_philosopher | topic: versions   | Philosopher version                               |
| versions_fragpipe    | topic: versions   | FragPipe version                                  |

## Parameters

| Parameter              | Default                                           | Description                                                        |
| ---------------------- | ------------------------------------------------- | ------------------------------------------------------------------ |
| ext.args               | ''                                                | Additional arguments for `philosopher workspace --clean --nocheck` |
| ext.prefix             | `${meta.id}`                                      | Output directory name                                              |
| ext.fragpipe_tools_dir | `/fragpipe_bin/fragpipe-24.0/fragpipe-24.0/tools` | FragPipe tools directory                                           |

## Container

The licensed FragPipe image given with `--fragpipe_container`.

## Usage

`FRAGPIPE_PHILOSOPHER_QUANT` (`subworkflows/local/fragpipe_philosopher_quant/main.nf`) passes the cleaned directory to downstream tools.
The pipeline publishes the PHILOSOPHERFILTER tables in `philosopher/` and keeps the cleaned copy in the work directory.

## References

- [Philosopher](https://philosopher.nesvilab.org/)
- [Publication](https://doi.org/10.1038/s41592-020-0912-y)
