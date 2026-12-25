# Developer source and layout

NativeDNG 1.0 is the public release name for the exact verified V10.5 development build; existing internal identifiers and checksums remain unchanged.

The source implements new functionality and edits existing machine code. Nikon's original proprietary source is not available. This is a hybrid ARM/Thumb assembly, Python linker, compressor/container tools and exact address/old/new patch journals, not an SDK or an original-source replacement.

| Area | Source |
|---|---|
| Original capture hook, path/locking, DNG header/metadata helpers, packed-sensor conversion | v8test/*.S, layout.py |
| Metadata snapshot/white balance and capture linking | v9stage1/stage1.S; v9stage4/link_v9.py |
| Optical corrections, DNG constants and empirical color | v9stage3/profile.py, fit_lens.py, fit_colour.py, profile_full.json, profile_full.bin, DNG_header_prefix.bin |
| Initial V9 from stock, exact compression | v9stage4/build_v9.py, lzss_v9.py; v8test/container_codec.py |
| Prelinked build path | v9stage4/prelinked.json (only linked new blocks, expected native anchors and three detours) |
| V9.1 white balance | v91/patch_v91.py |
| Fine+RAW menu/state | v10/reproduction/prototype.py, prototype_patches.json, rebuild.py |
| Aligned writes, speed and diagnostics | v101, v102 reproduction code and journals |
| Preallocation / native write | v103/reproduction and v103/evidence/prealloc.S |
| Optimized repacker and allocator snapshot | v104/reproduction/repack8.S, repack_compact.S, snapshot.S, patch.py, patches.json |
| V10.5 pool adjustment and guard | v105/reproduction/guard.S, patch.py, patches.json, rebuild.py |
| DNG timing inspection | read_timing.py |

Root build programs are the supported entry points: `patch.py` (prelinked, stdlib only) and `build_from_source.py` (assembles V9 then applies exact journals). The adapted V9 builder uses SHA-256 of stock decompressed sections instead of loading three redundant stock files; both paths require the exact stock container. The original five unrelated records and trailer are preserved, along with all six checksums. All generated bins are written to local temporary storage until verified. The prelinked entries and small DNG binary constants are generated payload data, not complete firmware or extracted stock sections.

Stage folders retain historical research source and tests, including prototype patch generators that use expanded images and original fixtures from the development workspace. They are not supported standalone build entry points and should not be used to install intermediate candidates. Some earlier comments refer to earlier approval/testing status; the release-wide status is in VALIDATION.md. No test photos, stock dumps, complete candidate images, full Ghidra database, or user-specific file identifiers are required to rebuild. Historical sources are supplied for provenance, not claimed individually portable.

Both build routes use independent processing from stock, then verify exact hashes through V9, V9.1, V10, V10.1, V10.2, V10.3, V10.4 and V10.5. Only the last candidate is the intended install. No camera I/O occurs during the build. Do not edit addresses or bypass verifications to support different hashes or models.

Optional P105 diagnostics: `python read_timing.py DSCN1234.DNG` reads original DNG timing and selected staging buffer. These times describe the RAW transaction, not full shutter-to-ready latency.
