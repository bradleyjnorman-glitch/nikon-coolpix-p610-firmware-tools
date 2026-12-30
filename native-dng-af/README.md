# Nikon COOLPIX P610 — NativeDNG + AF

This is the exact camera-tested autofocus development build (Trial 4), based on NativeDNG 1.0 and Nikon V1.3. It retains Fine+RAW alongside Normal and Fine. It is intended to improve low-contrast and dark-subject autofocus; it does not add phase detection or promise a fixed speed/accuracy improvement. Full original and modified Nikon firmware files are not distributed.

**Experimental community firmware, not Nikon-approved. Tested on one camera only. A failed flash may permanently disable the camera; there is no verified brick recovery.**

## Build

**[Download the complete source ZIP](P610_NativeDNG_AF_Source.zip)** first. The individual source files visible on GitHub are provided for review; the ZIP contains the complete NativeDNG base and build dependencies.

1. Obtain [official Nikon P610 V1.3 firmware](https://downloadcenter.nikonimglib.com/en/download/fw/300.html), extract it on your computer. You can also use an existing exact NativeDNG 1.0 binary as the input.
2. Install Python 3.9+ and extract this complete source ZIP to a normal local folder. Put the input BIN in `stock/firmware.bin`, then double-click **BUILD_WINDOWS.cmd**.
3. Alternatively run `py -3 patch_af.py "C:\path\to\firmware.bin"` (Windows) or `python3 patch_af.py /path/to/firmware.bin` (Linux/macOS). No third-party Python modules are needed. Do not use Python -O.
4. The final file is **output-af/firmware/firmware.bin**. Verify with `py -3 patch_af.py --verify output-af/firmware/firmware.bin` or the equivalent Python 3 command. Follow [INSTALL.md](INSTALL.md) before flashing. There is no need to flash any intermediate firmware.

| Accepted input/output | SHA-256 |
|---|---|
| Official Nikon V1.3 | `0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed` |
| NativeDNG 1.0 input (V10.5) | `5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0` |
| NativeDNG + AF final | `f36d5fdf830843514dd0039b04199e12f0b8ebd9a5d67b2ac30a0bd65fd599a9` |

All three are exactly 70,624,672 bytes. Never install a file with a different hash. If you've already installed the exact final trial, no reflash is needed.

The original NativeDNG 1.0 source and build path are included unchanged, beside the additional AF builder and patch journal. Base-build reference documents are in `base-documentation/`; **use this README and INSTALL.md for the AF build**, not the older instructions. `patch.py` and `BUILD_WINDOWS_BASE.cmd` still produce the RAW-only base, not the AF version. The AF builder was executed and produced the exact physically tested final binary from NativeDNG 1.0. The stock-to-base build was independently validated for NativeDNG 1.0 in the earlier release; the combined stock-input wrapper and Windows launcher have not been independently re-run from stock for this update.

## What changed

- Native adaptive lower-frequency contrast filters are used in two selected scene states; the existing special low-frequency policy is retained.
- At the 1200 mm equivalent optical zoom position only (native index 40; the P610 actually reaches 1440 mm optically), a coarse focus search may sample more closely (42 to 30 native motor-position units) when the original effective range fits safely within the camera's existing sample capacity. Otherwise the original 42 is retained. Fine search steps and other zoom positions, including 1440 mm, are unchanged.
- One native mode-8, filter-1 contrast offset callback returns 36 instead of 45. This targets the signal conditions seen in the low-contrast planter tests.
- Original focus confirmation and rejection checks, motor travel limits, exposure/gain policies and the NativeDNG capture path are retained. No rejection flag is forced to success.

See [VALIDATION.md](VALIDATION.md) for the physical results, limitations and verification. The optional Fine+RAW behavior, limitations and recovery cautions in the previous release still apply.
