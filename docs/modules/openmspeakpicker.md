# OPENMSPEAKPICKER

Centroid peak picking using OpenMS PeakPickerHiRes.

## Description

OPENMSPEAKPICKER converts profile-mode mass spectra to centroid mode using the PeakPickerHiRes algorithm from OpenMS.
Centroided spectra are required by most downstream proteomics analysis tools (database search, quantification, etc.).
This module supports in-memory or low-memory processing modes and configurable MS levels for peak picking.

## Inputs

| Channel   | Type     | Description                                               |
| --------- | -------- | --------------------------------------------------------- |
| meta      | val(map) | Sample metadata map (`meta.id` is the default log prefix) |
| mzml_file | path     | Input mzML file in profile mode (`*.mzML`)                |

## Outputs

| Channel         | Type                          | Description                                                  |
| --------------- | ----------------------------- | ------------------------------------------------------------ |
| mzmls_picked    | tuple(meta, path)             | Centroided file in `picked/` with the original mzML filename |
| versions_openms | tuple(process, tool, version) | PeakPickerHiRes version (topic: `versions`)                  |
| log             | tuple(meta, path)             | Peak picking log (`<prefix>_pp.log`)                         |

## Parameters

| Parameter                    | Default   | Description                                            |
| ---------------------------- | --------- | ------------------------------------------------------ |
| ext.prefix                   | `meta.id` | Log file prefix                                        |
| ext.args                     | See below | Arguments passed to `PeakPickerHiRes`                  |
| params.peakpicking_inmemory  | `false`   | Selects `lowmemory` by default or `inmemory` when true |
| params.peakpicking_ms_levels | `null`    | Sets `-algorithm:ms_levels` when supplied              |
| params.pp_debug              | `0`       | Sets `-debug`                                          |

`conf/modules.config` builds `ext.args` from the three pipeline parameters above.

## Container

`community.wave.seqera.io/library/openms:3.6.0--88df48c0a426b7f7` (bioconda OpenMS 3.6.0, the image of nf-core/modules openms modules; `environment.yml`)

## Usage

Enable `--openms_peakpicking` to run this step in `FILE_PREPARATION` (`subworkflows/local/file_preparation/main.nf`).
It processes mzML inputs and mzML files converted from Thermo `.raw`. Bruker `.d` and `.dia` inputs bypass this step.

## References

- [PeakPickerHiRes Documentation](https://abibuilder.cs.uni-tuebingen.de/archive/openms/Documentation/nightly/html/TOPP_PeakPickerHiRes.html)
- [OpenMS homepage](https://www.openms.de/)
