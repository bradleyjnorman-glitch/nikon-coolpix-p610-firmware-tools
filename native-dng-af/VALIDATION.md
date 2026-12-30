# NativeDNG + AF — test results (30 December 2026)

This is an experimental modification tested on one Nikon COOLPIX P610. The author shot 171 original test JPEGs across development, including repeated low-contrast tests and a final varied photo walk. Nikon's native AF diagnostic records in original JPEGs were decoded to compare acquisition results, focus peaks, scan settings and timing. Original imagery, private logs and firmware dumps are not distributed.

| Test | Result |
|---|---|
| Indoor early filter experiment | 5/19 native confirmations versus 15/22 with the adaptive lower-filter policy; subjects, zoom and lighting were not matched. Some accepted images were soft. |
| Low-contrast planter, 1200 mm, finer step only | 2/6 visually focused. |
| Same target, 1200 mm, final reduced offset and finer step | 6/9 visually focused. |
| Same target, 1000 mm, final build | 3/4 visually focused. |
| Final varied walk, indoor and outdoor, 24–1440 mm equivalent | 17/18 native focus confirmations, all nine outdoor frames accepted. One clear failure at 300 mm indoors. Some accepted indoor frames were soft at 0.4–0.77 seconds handheld; motion blur is a plausible contributor. 1440 mm is full optical zoom, confirmed by EXIF actual focal length 258 mm and no digital zoom, matching [Nikon’s specifications](https://www.nikon.com/company/news/2015/0210_cpx_02/). |

These are actual small test batches, not a controlled stock-versus-modified benchmark or evidence of a universal percentage improvement. Native confirmation is not proof of sharpness. Dense search may increase time in a full sweep, while low-contrast errors and hunting still occur. The final build was accepted by the camera owner after this real-world use. No further experimental tuning was warranted on available evidence.

## Offline verification

The patch journal preserves the exact tested development sequence: NativeDNG 1.0 to the bounded coarse-step and adaptive-filter candidate (197 changed expanded text bytes), then the one-byte native offset change. All inputs, expanded text hashes, intermediate and final binary hashes must match. The compressed code occupied the same number of 512-byte sectors; other five container records and trailer are unchanged. Container checksums and decode/re-encode round trips verified. The development coarse-step code was checked against the original with 55,040 modeled control-flow cases; the native bounds getter was stubbed, not a physical motor simulation. All camera changes were tested on the author's own camera.

The additive source builder was run locally with the exact NativeDNG 1.0 input, and its output compared byte-for-byte to the installed final test image. The original stock-to-base build was already verified independently in the previous release. The new Windows launcher has not been executed on Windows. The final image SHA-256 is `f36d5fdf830843514dd0039b04199e12f0b8ebd9a5d67b2ac30a0bd65fd599a9`.

Full 12-bit RGGB, 4624×3470 matching JPEG/DNG capture was physically verified in the preceding AF test build; decoded raw strip exactly 24,067,920 bytes with nonconstant valid sample data. Final build changes only the AF offset byte relative to that verified firmware, and the RAW path is identical; a fresh final-build DNG has not independently been analyzed. For RAW limitations see base-documentation.

No guarantee of compatibility beyond the tested camera, or recovery if flashing fails.
