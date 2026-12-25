# Nikon COOLPIX P610 NativeDNG — V10.5 installation

NativeDNG 1.0 is the public release name for the exact verified V10.5 development build; existing internal identifiers and checksums remain unchanged.

**Experimental community firmware, not Nikon-approved.** Tested on one P610. There is no verified recovery from a failed update or an unbootable camera. A failed installation can permanently disable the camera or damage files. Install only if you accept these risks. If you already have the exact tested V10.5 installed, do not reflash it.

## Requirements

- Nikon COOLPIX P610 only, based on Nikon's V1.3 firmware. No other camera model or regional variant has been independently validated.
- Fully charged battery and a spare, backed-up SD card. Do not use a card with irreplaceable photographs. Format the card in the camera before copying firmware (formatting erases the card).
- Use the exact tested binary. The project version is V10.5; the camera's own version display may still show V1.3.

## Prepare the SD card (Windows)

1. Extract the private install ZIP on your computer, or build the binary using the source package.
2. Verify the exact 70,624,672-byte binary. From PowerShell in the extracted directory:
   `Get-FileHash .\firmware\firmware.bin -Algorithm SHA256`
   For source-built output use `.\output\firmware\firmware.bin`.
   The result must be **5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0**. Case does not matter.
3. Copy the entire **firmware** folder to the root of the formatted card. The resulting structure is:

   ```text
   SD card/
     firmware/
       firmware.bin
   ```

   No nested firmware folders, ZIP files or additional BIN files.
4. Safely eject the SD card and insert it into the powered-off camera.

## Install

1. Switch on the P610. In Setup, select **Firmware version**.
2. If an update prompt appears, check that you accept the risk, then follow its on-screen instructions.
3. Do not turn off the camera, remove its battery or card, or press unrelated controls while updating. Let the update finish completely.
4. Once the update reports completion, turn the camera off and remove the card. On the computer, remove the firmware folder from the card (retain a copy on your computer).
5. Reinsert the card, power on and open the shooting Image quality menu. The new Fine+RAW choice is the functional indication; do not expect a displayed Nikon version of 10.5.
6. If the update is not offered or is rejected, **stop**. Do not rename other firmware, force a downgrade or attempt unsupported service procedures.

The Nikon official update procedure is at https://downloadcenter.nikonimglib.com/en/download/fw/300.html . It lists stock upgrades from V1.0–V1.2 to V1.3. Acceptance of a same-version modified or stock image is not guaranteed on other cameras.

## First-use test

Use P mode, full-resolution images, single shooting. Turn off image review if desired. Take one Normal, one Fine and one Fine+RAW shot. Verify the first two produce JPEG only, and the third produces DSCNxxxx.JPG and DSCNxxxx.DNG with matching stems in the same DCIM folder. Open both on your computer. Select Fine+RAW, power cycle, confirm selection persists, and take another shot. Stop on unexpected operation. No intentional power interruption or removal during a write.

## Use / limitations

- **Normal** and **Fine** are ordinary JPEG-only modes. **Fine+RAW** adds genuine sensor DNG alongside the Fine JPEG for supported single shooting in P/A/S/M at full resolution. Continuous and pre-shooting remain JPEG-only by design. Other drive, scene, special processing or image-size combinations have not been qualified.
- DNG is uncompressed 12-bit RGGB, 4624 x 3470, approximately 24 MB. JPEG may be cropped and processed differently.
- Optional embedded lens-distortion correction covers 43 focal positions (16 measured, 27 interpolated); support varies by RAW editor. Uncorrected wide-end images may show dark corners. Color is empirical, not a calibrated Adobe/Nikon profile. DNG may differ from the JPEG; adjust WB/rendering to taste. Orientation is fixed at 1; portrait rotation may require adjustment. DNG timestamp may precede the JPEG by 1–2 seconds.
- RAW can be skipped without an on-screen error when capture/storage conditions are unsuitable, e.g. lock contention, file collision or uncertain naming/folder state. Check the DNG exists after important shots; JPEG remains the expected output. Do not rely on experimental RAW as the sole copy of critical photographs.
- RAW transaction measured 1.46–1.50 seconds in the final 13-shot test, excluding other capture/AF/readiness time. Actual speed varies. Native allocation can fall back from 128 KiB to 64 or 16 KiB.
- The 24-byte P105 diagnostic footer remains in the DNG. This is intentional to preserve the tested binary.
- Wi-Fi, portrait capture and all special shooting modes are not comprehensively tested. Power loss or storage failure can corrupt files or leave orphaned card allocations.

## Disable RAW without flashing / recovery limits

Select **Fine** or **Normal**. Alternatively, create an empty file named exactly `RAWOFF.TXT` in the root of the SD card (ensure Windows has not added another .txt extension) while the camera is off. Remove it to re-enable RAW when Fine+RAW is selected.

Keep your original Nikon V1.3 firmware and its checksum backed up on the computer. If the camera works and its updater explicitly accepts the official original firmware, you may use Nikon's official update procedure to attempt to return to stock. Stock reinstallation from V10.5 and recovery after a failed flash are not verified; a same-version update may be refused. Do not treat this as a guaranteed rollback. If an update is refused or the camera no longer boots, stop rather than forcing a flash.
