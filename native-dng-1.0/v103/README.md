# Nikon COOLPIX P610 — V10.3 native DNG preallocation experiment
**NOT APPROVED FOR INSTALLATION.** Separate informed authorization required. Experimental firmware can fail to boot, corrupt files or brick the camera. No verified recovery procedure. V10.2 is the physically tested baseline.

## Changes
Use native file seek 0x1c94cc to reserve the entire 24,068,944-byte DNG header + Bayer payload before writing, then rewind and use existing aligned writes. Normal close publishes the new file only after full payload completion. Use original new-file abort 0x1cb464 (stock movie task caller 0xe4080) if seek, header or Bayer payload fails. Native open defers directory publication; no temporary-file rename. Optional diagnostics footer may fail without invalidating complete Bayer payload. Timing footer includes preallocation but excludes open, initial buffer acquisition, footer, close and JPEG. No changes to DNG pixels/tags, menu, autofocus, staging buffer sizes, JPEG or heap.

The contiguous-filesystem synthetic model reduces allocation requests from hundreds to one for 32/64/128 KiB cluster geometry, not the number of bytes written. Actual card speedup unknown, including fragmentation effects.

## Verification
V10.2 base SHA-256 22cef3b51f7501838cf97c837ef076ddec5df35aaefc7db1ff1967b6c35be64d.
V10.3 SHA-256 4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5, 70,624,672 bytes. Four decoded patch hunks (132 bytes); same section allocation, compressed rodata length, BSS, heap and all unrelated records. Independent standard-library reproduction, exact modeled boot-loader section transfer and menu tests.
25 integrated capture cases and 42 native seek/write/abort/close cases passed. Exact prior physical Bayer fixture and LibRaw unpack; real ARM code executed with mocked native API and/or directory/media operations, not a physical SD card. Native close flush failure or interruption can leave an orphaned allocation; no proof of power-loss safety. Do not remove card or power while writing. Normal abort releases modeled extents, no incomplete DNG published.
## Reproduce
Run python reproduction/rebuild.py <exact V10.2 BIN> <output.bin> (without -O). Patch journal and standalone codec included. Test sources are project-dependent evidence, not standalone physical verification.
## Physical test only after approval
Same Lexar Silver, preview off, prefocus; three Fine+RAW shots; record shutter-to-ready and send one original DNG, not an editor export. Check Greycard one DNG and matching JPEG. Baseline V10.2 P101 1882ms total, 628ms repack, 1254ms residual, 64KiB. If anomaly stop. Keep known working V10.2 package.
