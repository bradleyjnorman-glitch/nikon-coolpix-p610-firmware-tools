# Nikon COOLPIX P610 firmware tools

Offline static analysis of expanded Nikon COOLPIX P610 firmware v1.3. This initial contribution documents firmware analysis only; no RAW capture patch is included or claimed.

## Firmware identity

- Expanded image: `P610_v1.3_expanded.bin`, 7,067,486 bytes.
- SHA-256: `f141215aa930ca07fd5146bc69e9cc8ae6580ec37165b12b8e3b2f48f693690b`.
- Actual ROM mapping: `0x2800`; Ghidra image-base property: `0x0`.
- Ghidra 11.4.2, `ARM:LE:32:v7`, default compiler.

## Reproduce locally

Requires Windows, Ghidra 11.4.2 and an existing analyzed Ghidra project named `P610` in your user profile, containing the exact expanded image mapped at 0x2800. This repository does not include an expansion utility or original project. Close Ghidra first. From PowerShell in this directory run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Run_P610_Export.ps1 -Ghidra 'C:\path\to\ghidra_11.4.2_PUBLIC'
```

The launcher copies the project, runs enabled analyzers, and exports to `P610_Full_Export` in your user profile. Keep that directory for resume support. The Java script verifies the mapped image hash. To build the SQLite index locally with Python 3:

```sh
python build_index.py /path/to/P610_Firmware_Export.zip /path/to/P610_Firmware_Index.sqlite
```

The export and index contain firmware-derived material; the local originals also contain Nikon firmware bytes. Review redistribution rights before publishing any such material. No camera connection or flashing is required. The public launcher and index-builder paths were adapted from the locally executed scripts; these adaptations have not been tested on Windows.

## Results and limitations

25,014 identified functions, 25,014 successful decompilations, zero reported failures; 1,628,934 recognized instructions, 665,020 stored cross-references and 152,330 recorded call relationships. Instruction bytes were checked against the mapped image. Decompilation is approximate, and indirect calls, unclassified regions and runtime behavior remain unresolved. Successful decompilation does not imply semantic correctness.

See `audit_counts.json` for the original index audit. RAW capture research is deliberately deferred to a later contribution.
