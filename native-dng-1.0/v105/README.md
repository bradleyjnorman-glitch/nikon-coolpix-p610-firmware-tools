# P610 V10.5 — native 128 KiB opportunity experiment
**NOT APPROVED FOR INSTALLATION.** Separate informed approval required. Experimental firmware may fail to boot, corrupt files, or brick the camera. No verified recovery. V10.4 is confirmed on the test camera.

## Changes
Return 8 KiB of the unused 16 KiB previously reserved from the C heap to native RTOS pool1 at boot: base 0x81662440 -> 0x81660440; native pool size 0xd7600 -> 0xd9600; same end 0x81739a40, descriptor 5960 -> 6016 whole pages, 7168 additional usable bytes. .rtosmem descriptor changes start and length in parallel, same end 0x8173da40. Existing C heap limit, high code, other allocations, stack addresses, section sizes and loader sector geometry remain unchanged. Gap 0x1240 (4672 bytes) after full code section. No borrowing Wi-Fi, POI or precapture buffers. Two aligned-looking literal values in opaque rodata had no indexed xrefs/defined data; static analysis cannot prove all computed uses absent.

128 KiB requested only if preallocation snapshot reports at least 0x21080 free bytes (128 KiB + 128-byte allocation rounding + 4 KiB margin), otherwise 64 KiB. Native nonblocking allocator still determines actual success, existing 64 KiB/16 KiB fallback. Snapshot guard is advisory, not atomic with allocation; cannot guarantee reserve under concurrent tasks. P105 footer format same 24 bytes. No change to image data, repacker, menu, file handling or calibration.

## Evidence
Physical V10.4 DSCN3478/3480 both LibRaw unpack successfully; 1662/1697ms total, 422/433ms repack, 64 KiB, 131072 free and 129920 largest. Native ARM allocator simulation with identical occupied page count and 9-page free hole reproduces these exact original free readings, fails 128 KiB in original pool; enlarged pool free 138240/largest 137088, succeeds 128 KiB, 7040 free afterward, additional 4096 allocation succeeds, free/coalescing tested. Real boot occupancy can differ.
30 integrated capture/failure cases, 100 native allocation comparisons, invalid snapshot and bounded walk, 6 guard boundary scenarios, native boot initializer, modeled IPL and native menu checks PASS. These are offline CPU/FS models; actual updater, DMA, SD, concurrent activity and performance unknown.

V10.4 source SHA-256 002bded316a4cc70ee114070b1affea88d1be6dcf1d740a83901650f7af3b518.
V10.5 SHA-256 5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0.
Independent reproduction: python reproduction/rebuild.py <exact V10.4 BIN> <output.bin> --verify (no -O).

## Physical test only after approval
Same card, preview off; verify startup and menu, three prefocused Fine+RAW shots, send first/third original DNGs and time shutter-to-ready. Check JPEG and Greycard. Stop if camera behaves unexpectedly. Do not test on card containing irreplaceable photos. V10.4 baseline 1662/1697ms at 64KiB.
