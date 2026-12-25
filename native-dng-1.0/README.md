# Nikon COOLPIX P610 — NativeDNG 1.0

Experimental, physically tested community modification for the Nikon COOLPIX P610, based on stock V1.3. Not endorsed by Nikon. Use at your own risk; permanent camera failure is possible, and no brick-recovery procedure has been verified.

Adds **Fine+RAW** to Image quality alongside Normal and Fine. Eligible full-resolution P/A/S/M single exposures produce a genuine 12-bit Bayer DNG and Fine JPEG in the same folder. Continuous and pre-shooting deliberately remain JPEG-only. **NativeDNG 1.0** is the public release name for the frozen, physically tested development build V10.5. The firmware bytes, hashes and behavior are unchanged.

## Build the exact tested firmware from Nikon stock

1. Obtain Nikon's official P610 V1.3 firmware from https://downloadcenter.nikonimglib.com/en/download/fw/300.html . Extract using Nikon's instructions. The input is the extracted `firmware/firmware.bin`, **not** the EXE/DMG and not a previously modified firmware.
2. Install Python 3.9 or newer. Extract this ZIP to a normal local Windows folder (NTFS recommended; not directly onto the SD card). Save the original Nikon BIN separately.
3. Create a folder called `stock` beside `patch.py` and copy the original BIN into it as `firmware.bin`. Double-click `BUILD_WINDOWS.cmd`. Or run:
   ```powershell
   py -3 patch.py "C:\path\to\original\firmware.bin"
   ```
   On macOS/Linux use `python3 patch.py /path/to/original/firmware.bin`.
4. The patcher requires no assembler or third-party Python packages. It validates the original hash, applies the prelinked new code with historical patch journals and repacks the firmware. It checks every intermediate hash and saves only the final verified file at `output/firmware/firmware.bin`. It can take a few minutes and uses temporary intermediate files. Do not run optimized Python (-O).
5. Verify:
   ```powershell
   py -3 patch.py --verify output/firmware/firmware.bin
   ```
6. Read [INSTALL.md](INSTALL.md) completely before installing.

| File | SHA-256 |
|---|---|
| Original Nikon V1.3 | `0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed` |
| Tested NativeDNG V10.5 | `5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0` |

Both files are 70,624,672 bytes. Never flash a file with a different hash. The source archive intentionally contains neither Nikon's complete stock firmware nor a complete modified firmware image.

## Development source

For an independent rebuild using the ARM/Thumb assembly and the stage-specific patch journals:

```powershell
py -3 -m pip install -r requirements.txt
py -3 build_from_source.py "C:\path\to\original\firmware.bin"
```

See [SOURCE.md](SOURCE.md) for paths, provenance, and test scope and [VALIDATION.md](VALIDATION.md) for the results. The developer build uses Keystone 0.9.2 and Capstone 5.0.9. The full set of historical research tests is provided for reference; some require the original research workspace and private image fixtures, which are not redistributed. The exact production build does not need those fixtures.

## Distribution

This is a modification of Nikon firmware, not the original Nikon source code. Nikon's download page states that reproduction of its firmware is not permitted. Obtain stock directly from Nikon; do not redistribute full stock or modified firmware images. The first public release is source-only. No open-source license or permission to redistribute Nikon material is asserted. The downloadable ZIP retains its original development documentation and exact verified bytes.
