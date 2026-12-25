# V10.5 validation — 24 December 2026

NativeDNG 1.0 is the public release name for the exact verified V10.5 development build; existing internal identifiers and checksums remain unchanged.

**Frozen final development build, experimental; tested on one physical camera only.**
Final SHA-256: 5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0.

## Physical validation

- Final uploaded batch: 28 decoded JPEGs, 13 matched RAW DNGs, one 1080p video fully decoded (240 frames at 29.97 fps, stereo PCM audio). All 13 DNGs were independently unpacked as 4624 x 3470 12-bit RGGB and fully rendered using LibRaw 0.21.4. Two earlier V10.5 DNGs also unpacked successfully.
- All 52 shutter speed, aperture, ISO and focal-length values matched paired JPEG metadata (13 x 4). Test modes: P (3), A (4), S (3), M (3). Timestamp 1–2 seconds earlier in DNGs. The tested focal range included 24, 105 and 400 mm equivalent; earlier calibration covered the full zoom range.
- All 13 final DNGs used a 128 KiB staging buffer. The measured RAW transaction was 1460–1498 ms, mean 1478 ms; this is not the full shot-to-ready interval. 64/16 KiB fallback remains.
- Normal/Fine/Fine+RAW menu and setting retention confirmed by the tester. Continuous and pre-shooting produced JPEG only; single-shot RAW is the agreed scope. No other physical issue reported. Portrait orientation and Wi-Fi remain unverified.

## Offline validation

Exact stock and original candidate checksums, byte-identical reconstruction of V9 through V10.5, unchanged non-target container records, loader and heap bounds. Native CPU model checks passed: menu transitions, state persistence, 30 integrated capture/failure cases, 20 additional continuation/gating/path cases, 42 modeled FAT/exFAT error/abort cases, allocator snapshot/guard and native allocation comparisons, and 94 optical code executions across 43 focal positions (16 measured anchors and 27 interpolated). The actual updater, concurrent hardware scheduling, DMA, physical card flush and recovery are not fully modeled.

## Unresolved limitations

The reserve guard is advisory (not atomic) with finite native RAM availability; RAW can be skipped on an unsuitable capture/path/storage condition with no UI error. A storage failure can leave orphaned file allocation. No known guaranteed brick recovery. Color is empirical; lens correction is reader-dependent, fixed orientation is 1. Other regional variants, every shooting mode, portrait, Wi-Fi and all third-party RAW editors are not independently validated. No claim of Nikon support or universal safety. Further performance or autofocus changes are not included.

## Release packaging verification

Both fresh build routes (assembly + journals; Python standard-library prelinked + journals) succeeded on Linux/Python 3.12 with the exact external stock image and no previous candidates. All eight stage hashes agreed, and both final binaries were byte-for-byte identical to the tested V10.5. The verify-only command passed; supplying the modified BIN instead of stock was rejected with no output written. The Windows batch launcher is provided but was not executed on Windows. See BUILD_VERIFICATION.txt for the build transcripts.
