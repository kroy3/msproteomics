# PHILOSOPHERWORKSPACECLEAN

FragPipe's "Phi wrk clean": remove the Philosopher `.meta` workspace of a group work directory.

## Description

FragPipe runs `philosopher workspace --clean --nocheck` in every Philosopher work directory after the last Philosopher-dependent command (`FragpipeRun.java:2557-2583`, `CmdPhilosopherWorkspaceClean.java:43-48`), so no later tool (O-Pair, MBG, IonQuant, TMT-Integrator, ...) sees `.meta`.
This module copies the group directory to `${prefix}/` and runs the clean there.
Philosopher removes `.meta` only when it holds `meta.bin`; a workspace still present afterwards fails the task.
Groups whose quantification is followed by PHILOSOPHERREPORT are not cleaned here (`meta.report_after_quant`): the report cleans them.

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

Used in the `FRAGPIPE_PHILOSOPHER_QUANT` subworkflow (`subworkflows/local/fragpipe_philosopher_quant/main.nf`), step 4. Its output goes to FRAGPIPE_MATCHED_FRAGMENTS and the later tools; it is not published (its tables are PHILOSOPHERFILTER's, published in `philosopher/`).

## References

- [Philosopher](https://philosopher.nesvilab.org/)
- [Publication](https://doi.org/10.1038/s41592-020-0912-y)
