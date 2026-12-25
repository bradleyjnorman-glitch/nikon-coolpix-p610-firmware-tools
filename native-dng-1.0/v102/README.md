# Nikon COOLPIX P610 — V10.2 native DNG aligned-write experiment
**NOT APPROVED FOR INSTALLATION.** Specific informed authorization required before physical testing. This candidate is based on V10.1, which produced a diagnostic DNG on the test camera; V10 remains the last explicitly confirmed menu/persistence baseline. Experimental firmware can fail to boot, corrupt files, or brick the camera. No verified recovery procedure.

## Only change
The first Bayer payload write is shortened by 1024 bytes (the DNG header size) to align subsequent writes at multiples of the actual buffer length. Existing 128 -> 64 -> 16 KiB buffer selection, repacker, native write API, capture guards, DNG data and metadata, P101 diagnostic footer, menu order and persistence unchanged. No larger memory allocation, no preallocation, no asynchronous writing. The 20-byte patch replaces one ARM instruction and 16 bytes of the previously relocated swap routine's orphaned tail. Full branch/literal target scan in the Stage6 prototype. The number of outer write calls at 64 KiB remains 368, but actual native filesystem transfers may be reduced. Synthetic contiguous filesystem model with 64 KiB buffer: 32 KiB cluster 736->370; 64 KiB cluster 736->369; 128 KiB cluster 552->369 (incl header, excl footer). SD driver model also shows fewer low-level transfer operations, varying by geometry. Counts not physical timings, no claim of real-world speed improvement.

## Exact build
V10.1 source SHA-256 710cdb5daa9a95dc60d4629893e57cb0878027f1501dfed6af00642e2947f9b8.
V10.2 candidate SHA-256 22cef3b51f7501838cf97c837ef076ddec5df35aaefc7db1ff1967b6c35be64d (70,624,672 bytes).
All six record checksums, other five records identical; exact decoded patch journal. Identical compressed rodata length 3,041,128 bytes and section margin 152 bytes. Same loader/sector layout, .ROM.prog, .ROM.lang0, text/data, BSS and heap boundaries. Native modeled IPL, menu, capture, continuation and error regressions. Standalone standard-library rebuild byte-identical; same verified codec algorithm. Physical flash/update/boot, UI and real storage timings not tested.

## Reproduce
Only root BIN is candidate. Run python reproduction/rebuild.py <exact V10.1 BIN> <output.bin> without -O, with accompanying patch journal, checks known base and final digest. Test sources use established project fixtures. Diagnostic reader: python read_timing.py <original camera DNG>.

## Physical test only after separate approval
Verify boot, menu Fine+RAW / Fine / Normal. Take three prefocused Fine+RAW shots on the same Lexar Silver card, preview off. Time shutter-to-ready. Open one original DNG in Greycard and send it (not an editor export). Compare P101 V10.1 total 2594ms/repack 620ms/residual 1974ms, actual buffer 64 KiB. P101 total excludes allocation, final footer, close/cleanup/JPEG. Residual not pure SD bandwidth. If time permits check Normal/Fine JPEG-only and power cycle retention. Stop on unexpected behaviour. No extra calibration photographs required.
