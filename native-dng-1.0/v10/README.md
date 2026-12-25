# Nikon COOLPIX P610 — native DNG V10 experimental candidate

**NOT APPROVED FOR INSTALLATION.** P610 v1.3 platform only; requires specific informed authorization before physical testing. No verified brick recovery. V9.1 is the last physically validated baseline. Firmware modification may cause failed boot, menu hang, incorrect setting persistence, file corruption or permanent camera failure. No physical V10 test has occurred.

## Intended behaviour
Image quality menu, original order plus new third entry:
- Fine — JPEG only, original Fine compression.
- Normal — JPEG only, original Normal compression.
- Fine+RAW — original Fine JPEG plus genuine DNG in the same DCIM directory.

V9.1 capture, DNG metadata and colour, zoom profile, path and write speed unchanged apart from the explicit RAW enable gate. Menu text is English in all locales for the new row. RAW currently reuses FINE bitmap/status art; some legacy displays may hide the status at index 2. Unavailable/special quality states show Normal rather than falsely indicating RAW. Normal/Fine/RAW selection expected to persist through native settings, not yet verified on camera. Existing unsupported capture-mode restrictions remain. Stock PTP compression selection clears RAW intent. No new speed optimisation.

## Verified offline
- Exact V9.1 input SHA-256 b71aba374bec3343761ca1fe75e0c36682a9cddef251e8ab79d34721a51b1034.
- V10 candidate SHA-256 355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6, 70,624,672 bytes.
- Six container checksums; non-target data and other five records unchanged; exact decoded patch journal readback.
- Native modeled IPL readback, BSS, heap limits. Packed section margins 712 / 156 bytes.
- Actual native lookup, 3 labels, 9 menu transitions, 75 pack/unpack cases, 8 inline decode cases, 15 PTP setter cases, 6 mode-restore cases, RAM save/restore and bounded art callback. The unused 24-byte tail of the replaced quality switch case has no direct branch/pointer or switch-table entry into it. Stock known compression codes do not emit packed token 5; unknown pre-existing NVRAM bytes or scene/alternate UI routes are not exhaustively verified.
- 33 capture/fault model tests, 10 stock continuation ABI/cache comparisons; full DNGs opened/unpacked by LibRaw with original physical Bayer fixture and unchanged V9.1 metadata. Hardware acquisition, storage and nonvolatile I/O modeled; full LCD/menu navigation and boot/update not simulated. Modeled tests do not guarantee physical safety.

## Rebuild
The root BIN is the only candidate. All other files are offline documentation and code. In reproduction/, run Python 3 rebuild.py <exact V9.1 BIN> <output path> (without -O). It validates every old byte against the patch journal and asserts the exact V10 SHA-256. Other test sources are retained as research provenance and use the established project workspace fixtures/dependencies.

## First physical validation, only after approval
Boot and confirm original camera operation. Open Image quality, verify all three rows appear and work. Take one Normal, one Fine, and one Fine+RAW shot; verify two JPEG-only captures and one DNG/JPEG pair. Open DNG in Greycard. Power-cycle after selecting Fine+RAW, confirm selection and capture persist, then switch to Fine and verify no DNG. Stop on unintended behaviour. Do not proceed to speed optimisation until this passes.
