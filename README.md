# Nikon COOLPIX P610 firmware tools

Firmware research and NativeDNG for the Nikon COOLPIX P610, based on official V1.3 firmware.

## NativeDNG + AF — autofocus update (30 December 2026)

The latest camera-tested build retains NativeDNG 1.0 and improves the contrast-detection autofocus policy for difficult low-contrast subjects. It uses adaptive contrast filters, a bounded finer search at 1200 mm equivalent optical zoom and a targeted contrast-offset adjustment. Existing focus-confirmation checks and physical travel limits remain intact.

- **[Download NativeDNG + AF source ZIP](native-dng-af/P610_NativeDNG_AF_Source.zip)** (247,756 bytes).
- [Build instructions](native-dng-af/README.md)
- [Installation and limitations](native-dng-af/INSTALL.md)
- [AF test results and validation](native-dng-af/VALIDATION.md)
- [AF patch journal](native-dng-af/af_patches.json) · [builder source](native-dng-af/patch_af.py)

The final varied photo walk produced 17/18 native focus confirmations (all nine outdoor photos accepted); these are small real-world test batches, not a controlled before/after benchmark. Full 12-bit DNG capture was checked in the preceding AF test build, and the final change leaves the RAW path intact. The exact tested final firmware SHA-256 is `f36d5fdf830843514dd0039b04199e12f0b8ebd9a5d67b2ac30a0bd65fd599a9`. The source ZIP SHA-256 is `36a3885ed01344b346397a5695b1ef9eee0da27cf02d04fcf799b90f2a1e385e`.

**Experimental, tested on one camera; no verified brick recovery.** Source-only. Build locally from Nikon's official V1.3 or the exact NativeDNG 1.0 firmware. The original NativeDNG 1.0 release remains available below without changes.

## NativeDNG 1.0 — first public source release

Adds a **Fine+RAW** image quality option: genuine 12-bit Bayer DNG plus Fine JPEG for eligible full-resolution single shots in P/A/S/M. Continuous and pre-shooting remain JPEG-only. Measured RAW transaction time averaged approximately 1.48 seconds in the final 13-shot test; this is not total shutter-to-ready latency.

- **[Download NativeDNG 1.0 source ZIP](native-dng-1.0/P610_NativeDNG_1.0_Source.zip)** (236,818 bytes).
- [Build instructions and source](native-dng-1.0/README.md)
- [Installation and limitations](native-dng-1.0/INSTALL.md)
- [Physical and offline validation](native-dng-1.0/VALIDATION.md)
- [Developer source layout](native-dng-1.0/SOURCE.md)
- [Reproducibility transcripts](native-dng-1.0/BUILD_VERIFICATION.txt)

NativeDNG 1.0 is the public name for the exact physically tested development build V10.5. The original ZIP contents and binary hashes have not changed. ZIP SHA-256: `b1db1e322541b759e51bace5bdea8d35444bb32a2934f965abed6020ed3a6b09`. Both build routes reproduced the exact tested firmware from official Nikon V1.3. The Windows launcher has not independently been run on Windows.

**Warning:** Experimental; not Nikon-approved. Tested on one camera; no verified brick recovery. Neither complete original nor modified Nikon firmware images are included. Obtain stock directly from Nikon and build locally. No open-source license or permission to redistribute Nikon material is asserted.

## Original static-analysis tools

The following is the original research contribution, retained for reproducibility.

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

See `audit_counts.json` for the original index audit. NativeDNG 1.0 is documented above; the original research tools remain unchanged.
