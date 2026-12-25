# Nikon COOLPIX P610 — Native DNG V9 experimental candidate
**NOT APPROVED FOR INSTALLATION.** Offline validated only; this candidate has not been booted on a camera. Separate explicit informed approval is required before flashing. V8 DCIM remains the last physically verified version.

## Candidate
`v9stage4/P610_NativeDNG_V9_Experimental_NOT_APPROVED.bin` — 70,624,672 bytes
SHA-256: 9aec3da898114f020e1ed030c31aa59a7f0ac7b0bea62ed4d75959370e639ccf

Changes from V8 DCIM:
- Capture-time date and conditional fresh per-shot WB gains; omit invalid date and use a fixed neutral fallback if native gains cannot be verified.
- Full 43-position optical profile (16 directly measured focal anchors, 27 interpolated); optional DNG WarpRectilinear only when native focal metadata is valid. Readers may ignore it. Sensor Bayer samples unchanged.
- Empirical colour matrix fitted against JPEGs; not a spectrally measured profile. BlackLevel 200 retained.
- Same Normal JPEG-only / Fine JPEG+DNG, same DCIM pairing and RAWOFF.TXT root override. New menu and speed optimization are not part of this candidate.

## Offline evidence
- Exact original V1.3 size; six record checksums valid; five non-target records byte-identical; exact decode/reload and four changed existing native code/literal words verified.
- Native IPL linked-section walk executed in ARM926 emulation, with NAND and hardware decompression modeled. New 1,536-byte high section loaded at expected alias; existing sections delivered byte-for-byte; BSS clear and six heap boundary cases passed.
- 26 actual candidate capture-path cases: 11 full writes parsed/unpacked by LibRaw using original physical V8 Bayer data, five gated/rejection and ten storage/lock/fault cases. Eight stock comparison cases preserve ABI, flags/cache; differences in volatile caller scratch registers only.
- Scope: captures, RTC, storage, RTOS and hardware interfaces modeled; no real camera boot, updater, sustained heap pressure, write timing, actual colour/white balance or optical rendering verified. A simulated partial write can leave a partial DNG, as before.
- V9 introduces a formerly empty boot-loaded section and reduces C heap by 16 KiB, a different risk from V8. No verified brick recovery. Installation can fail or leave the camera unusable. Do not install without separate approval.

## Reproduction
Archive root contains exact patch sources, calibrated data, linked builder and test logs. Use Python with Unicorn 2.1.4, Keystone 0.9.2, Capstone 5.0.6 (tested); integration reader test requires Linux libraw.so.23. Place previously obtained original stock firmware at stock/stock-recovery/firmware-v1.3.bin and previously verified expanded ROM at stock/inputs/p610-expanded. Original stock firmware and expanded ROM are not duplicated in this archive. The stock decompressed rodata can be recreated with:
```
python v8test/extract_rodata.py stock/stock-recovery/firmware-v1.3.bin stock/rodata.bin
python v9stage4/build_v9.py
python v9stage4/test_boot.py
python v9stage4/test_v9.py
python v9stage4/test_differential.py
```
Stock initialized data and IPL test fixture included. The capture tests additionally require the original DSCN3423.DNG at v9research/photos/DSCN3423.DNG and the earlier P610 V5(1).zip under chat_files/ (not duplicated); they use original image payload/EXIF, not synthetic pictures. Build outputs exact decoded section blobs used by the test scripts. The Stage 1/3 source and calibration reference files capture the integrated inputs.

## Next gate
After separate informed approval, confirm camera starts and controls/playback operate normally, then Normal JPEG and Fine JPEG+DNG on the same focal length. Confirm same-folder paired files, per-shot date/WB, correct opening in Greycard; then compare at wide, middle and telephoto focal lengths. Record timing and check a power cycle. Stop if any abnormality occurs.
