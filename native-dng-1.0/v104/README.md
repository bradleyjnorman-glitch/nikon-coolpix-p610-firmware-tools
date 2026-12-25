# P610 V10.4 — read-only pool diagnostic + compact 8-word repacker
**NOT APPROVED FOR INSTALLATION.** Experimental build, independent informed approval required. Risk of unbootable camera or corrupted files; no verified recovery. V10.3 physical DNG opened/unpacked via LibRaw.

## Changes vs V10.3
- At existing pool1 allocation entry, snapshot native descriptor table before adaptive staging allocation. Reports total free whole-page bytes and largest contiguous run, in 24-byte P104 footer. Exact stock geometry validated (pool1 base 0x81662440, count 5960, descriptor 0x8171c840). Bounded to 512 extents, skips runs; invalid/too fragmented returns all-ones sentinel. Read-only, IRQ/FIQ mask restored, does not request larger RAM. Actual time overhead unmeasured; snapshot is instantaneous evidence, not guaranteed availability later.
- Compact 8-word repacker uses previously tested 4-word function for final 16-byte tail. 88 actual ARM926 test inputs against old code; output, ABI, bounds and memory accesses exact. 64 KiB loop 81,922 -> 73,733 dynamic instructions (~10% fewer); cannot translate directly to hardware speed.
- Existing 128/64/16 KiB attempts, preallocation/abort, menus, DNG pixels and metadata unchanged. P104 footer 24 bytes, total still excludes allocation and snapshot time.
- Entire image size unchanged; .ROM.prog 2048 -> 2560 bytes in pre-reserved RAM, .ROM.lang0 flash source moves one sector, original linked destination and bytes unchanged. No compressed section or heap changes. This is a loader-layout change, not yet physically verified.

## Build and tests
Source V10.3 SHA-256 4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5.
V10.4 SHA-256 002bded316a4cc70ee114070b1affea88d1be6dcf1d740a83901650f7af3b518.
Standard-library reproduction: python reproduction/rebuild.py <exact V10.3 BIN> <output.bin> --verify (do not use -O).
28 capture/abort/regression cases, 100 native allocator capacity comparisons, invalid metadata/walk-bound cases and modeled IRQ restoration, 88 repacker comparisons, native IPL section transfers with modeled NAND/decoder and native menu tests. Tests execute original ARM code with synthetic RAM/FS/API models; not actual updater, SD controller, interrupts or real camera performance.

## Test after explicit physical approval
Same Lexar Silver, preview off, three prefocused Fine+RAW shots, send first and last untouched DNGs. Check Greycard, matching JPEG and shutter-to-ready. P104 timing, total free and contiguous run determine whether larger allocations warrant development. V10.3 total/repack/residual 1857/629/1228ms, 64KiB. Stop on anomaly.
