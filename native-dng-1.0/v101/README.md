# Nikon COOLPIX P610 — V10.1 native DNG speed diagnostic
**EXPERIMENTAL — NOT APPROVED FOR INSTALLATION.** V10 is the physically validated baseline. This is a new untested candidate for the P610 v1.3 platform. A failed flash, boot or runtime may corrupt files or permanently brick the camera. No verified recovery procedure. Do not install without explicit approval of this exact build after reviewing the risk.

## Intended changes
- Image quality order: Fine+RAW, Fine, Normal. Existing native quality and persisted RAW marker unchanged. Fine and Normal remain JPEG-only; Fine+RAW produces matching Fine JPEG and DNG, same DCIM directory. RAW still uses FINE status art.
- Adaptive RAW staging: request 128 KiB + alignment, then 64 KiB if stock allocator reports unavailable, then existing 16 KiB stack fallback. Payload writer calls: 184 / 368 / 1469 respectively. Larger writes do not reduce disk bytes or necessarily improve physical speed. No change to the existing burst repacker, AF, RAW pixels, colour, EXIF, optical profile or DNG strip.
- Optional 16-byte P101 timing footer appended after successful full Bayer payload. Original DNG 24,068,944 bytes; complete V10.1 24,068,960 bytes. Fields little endian: magic P101, total ms, repack ms, buffer bytes. Total excludes allocation, final footer, close, cleanup and JPEG; residual is header/write/guards/overhead, not pure SD time. Partial or absent diagnostic footer is possible if that write fails; Bayer data unchanged. Existing metadata and strip lengths unchanged. Raw decoder tested, other editor compatibility remains physical test. Use read_timing.py with original untouched camera DNG.

## Exact offline checks
V10 SHA-256 355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6.
Candidate SHA-256 710cdb5daa9a95dc60d4629893e57cb0878027f1501dfed6af00642e2947f9b8 (70,624,672 bytes).
All six record checksums; five other records exact; byte-level patch journal; independent standard-library rebuild byte-identical. Menu selection, indirect native menu cursor lookup, bitmap, pack/unpack, PTP, model persistence and stock continuation verified in emulator. RAW capture, fallbacks, error paths, full Bayer equality and LibRaw decode tested with prior physical fixture. Emulator times are synthetic, not estimates of physical performance.
New loader layout: .ROM.prog grows by one 512-byte sector (1536 to 2048 bytes), .ROM.lang0 flash source shifts by 512 bytes. Linked RAM addresses and language bytes unchanged; modeled native IPL sector transfers, BSS and heap boundaries verified. However actual updater/flash, boot, LCD, SD controller, allocator occupancy on real camera are not simulated. This layout change increases risk compared with V10.

## Reproduction
Only the root BIN is a firmware candidate, not approved for installation. Run Python 3 reproduction/rebuild.py <exact V10 BIN> <output file> without -O. The script checks the old base hash and all patch bytes and asserts final hash. Research sources and transcripts require existing project fixtures and dependencies.

## Physical test if separately authorized
Boot, verify quality menu order and JPEG-only Fine/Normal. Select Fine+RAW and take 3 single shots with focus locked beforehand, same scene, focal length/card, timing from shutter to ready (not autofocus or review). Compare V10's prior ~3 sec. Open one DNG in Greycard and send that original DNG (not export) for P101 analysis. Power cycle and verify quality retained. Stop if unexpected behaviour. Do not flash until authorized. Keep V10 as known working baseline, not a proven brick recovery method.
