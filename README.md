# US Sony ZV-1 (firmware 2.01) unlock notes

Notes, manifests, and POSIX scripts for unlocking hidden features on a stock US-model Sony ZV-1 running firmware 2.01 (`29114_04.2021031701`), done from macOS (Apple Silicon).

This repo only contains docs, scripts, and patch manifests. No Sony firmware, shared libraries, backups, or device dumps are committed.

## Disclaimer

Modifying flash memory on a Sony ZV-1 is at your own risk. There is no known BootROM or fastboot recovery path. A bad write, the wrong firmware version, or losing power mid-write can permanently brick the camera.

These changes are unofficial and void Sony's warranty. The 5 GHz Wi-Fi Backup values (`0x00A5000B=12`, `0x00A5000C=19`) are US (`UC2`) profiles only; cameras from other regions have different regulatory rules and NVRAM profiles. Verify your own model, region, and firmware hashes before writing anything.

## What this unlocks

Items 1–10 and 17 were tested on a US ZV-1 running 2.01. Items 11–16 and 18 are in the current manifests and still need full on-camera testing (for item 15, uncompressed `.ARW` size at 40–42 MB and the `Lo`/`Mid`/`Hi` burst limits have been tested on hardware):

1. Superior Auto coexistence (`viewUnified8.so`, 1 site, 4 B): brings back the two-way Intelligent Auto (green) / Superior Auto (gold `iAuto+`) popup.
2. ISO AUTO Min. SS (`viewUnified2.so`, 8 sites, 13 B): adds Min. SS (26 values up to `1/32000`) to Exposure page `7/12`.
3. FTP Transfer for JPEG and RAW/ARW (5 donor `.so` libraries plus patches to `libObj.so`, `viewUnified4.so`, `viewUnified2.so`, and `CautionConfig.so`).
4. 5 GHz Wi-Fi for US `UC2` (`CautionConfig.so` `0xcafb00`, plus Backup attributes `0x00A5000B=12`, `0x00A5000C=19`, and `0x01071C54=01`).
5. 13 BIONZ X Creative Styles (`CautionConfig.so` `0xac82c8` and `viewUnified2.so` `0x865f8a`): Standard, Vivid, Neutral, Clear, Deep, Light, Portrait, Landscape, Sunset, NightScene, Autumnleaves, B/W, and Sepia.
6. Audio Signals (`CautionConfig.so` `0xcb06ec`): adds `Off (shutter)` and `On (other than shutter)`.
7. Exposure and metering extras (`viewUnified2.so`, Camera 1 Page `8/12`): adds `Spot Metering Link`, `AEL w/ shutter`, and `Exposure Std. Adjust`.
8. Display Quality (`viewUnified2.so`, Camera 2 Page `9/9`): adds `High` and `Standard` under `Audio signals` and `Write Date`.
9. Copyright Info (`viewUnified2.so`, Setup Page `6/6`).
10. Silent NTSC/PAL startup (`viewUnified2.so`, 2 sites, 6 B): silences the `"Running on PAL."` and `"Running on NTSC."` boot warning while keeping `NTSC/PAL Selector` in Setup.
11. Anti-Flicker Shoot (`viewUnified2.so`, Camera 2 Page `5/9`, 5 sites, 9 B): adds `Anti-Flicker Shoot` (`Off` / `On`) under `Shutter/SteadyShot`. Binary-verified across `viewUnified2.so`, `CautionConfig.so`, `libObj.so`, and `av-cam.bin`. Needs Mechanical Shutter (or `Shutter Type = Auto` at ≤ `1/2000s`) in P/A/S/M still mode and still needs testing under 50/60 Hz lighting.
12. Priority Set in AF-S & AF-C (`viewUnified2.so`, Camera 1 Page `6/12`): adds `Priority Set in AF-S` and `Priority Set in AF-C` (`AF` / `Release` / `Balanced Emphasis`).
13. Shutter AWB Lock & Exposure Step (`viewUnified2.so`, Camera 1 Page `10/12`): adds `Shutter AWB Lock` (`Shut. Halfway Down` / `Cont. Shooting` / `Off`) and `Exposure Step` (`0.3 EV` / `0.5 EV`) below `Soft Skin Effect`.
14. Save/Load Settings (`viewUnified2.so`, Setup Page `6/6`): adds `Save/Load Settings` (`SavingAndReadingCameraSetting`, backed by onboard `libInfraCameraAllSetting.so`) below `Copyright Info`.
15. RAW File Type (`viewUnified2.so`, Camera 1 Page `2/12` + 2-way `Cont. Hi` greyout, plus Backup `0x00050304=32 9a 00 00`): adds `RAW File Type` (`Compressed` / `Uncompressed`, backed by `pvt_ActionSetStillRawCompressMode` / `stl_raw_format`). Setting `0x00050304` fixes the remaining-shots counter (`BKID_IMAGING_DATSZ_RAW_UNCOMPRESS`: `0 → 39,474 KiB`, `2×` compressed `0x00050088`). A 2-way hook in `viewUnified2.so` greys out `Cont. Shooting: Hi` when `Uncompressed` is selected, and greys out `RAW File Type` when in `Cont. Shooting: Hi`. `Mid` and `Lo` stay enabled.
16. Write Serial Number (`viewUnified2.so`, Setup Page `6/6`): adds `Write Serial Number` (`On` / `Off`, writes body serial into EXIF).
17. Cont. Shoot. Length (`viewUnified2.so`, Camera 2 Page `5/9` + `0x5d8394`, 4 B): adds `ContShootRemain` (`AlwaysDisplay` / `ShootOnlyDisplay` / `NotDisplayed`, live burst buffer bar on HUD) and forces `MDT_0091_07_CONTINUOUS_SHOOTING_REMAINING_DISPLAY()` (`0x5d8394`: `movs r0, #1; bx lr`) to return `1`. Confirmed working in `Cont. Shooting: Hi` with `RAW File Type = Compressed`.
18. AF Frame Move Amt (`viewUnified2.so`, Camera 1 Page `10/12`): adds `AF Frame Move Amt` (`Standard` / `Large`).

## Compromises and known limits

- Slower cold boots (`WBI1` cleared): zeroing the first 512 B of `/dev/nflasha5` slows cold boots (after a battery pull or roughly a day idle) from ~0.5–1 s to ~3–5 s. Normal power off/on within minutes to hours stays ~0.5–1 s via RAM self-refresh.
- `/usr` disk space: the 5 FTP donor libraries use about 644 KiB of the ~9.8 MiB free on `/dev/nflasha15` (unjournaled `ext2`).
- Display Quality (`High`): sharper live view at the cost of higher battery draw.
- No PAL/NTSC boot reminder: silencing `0x3ddb74` and `0x3debb4` removes the `"Running on PAL."` and `"Running on NTSC."` startup warnings, so you have to track which video standard is active yourself.
- Uncompressed RAW size and burst limits: uncompressed `.ARW` files run about 40–42 MB (vs ~20 MB compressed), which halves card capacity and slows UHS-I burst clearing. On stock ZV-1, `BKID_IMAGING_DATSZ_RAW_UNCOMPRESS` (`0x00050304`) is `0`, so the remaining-shots counter reads high (e.g. `8k+` instead of `~3k` on a 128 GB card) until you set `0x00050304` to `32 9a 00 00` (`39,474 KiB`). Tested on hardware with `Uncompressed`: `Single` and `Cont. Shooting: Lo` run without hanging. `Cont. Shooting: Mid` is left enabled for short bursts, but holding it until the RTOS ring buffer fills slows and can freeze live view (requiring a battery pull). `Cont. Shooting: Hi` deadlocks quickly and is greyed out two ways by `viewUnified2.so`; don't save `Hi` + `Uncompressed` to `MR` slots.
- Why `Shoot. Timing Disp.` is excluded: it only draws overlays during blackout-free shooting (`MDT_7201_01_BLACKOUT_LESS_CONT_SHOOTING`), which is `0` on the ZV-1. On hardware, enabling it still showed normal blackout frames, so it was removed from the manifests.
- Settings to reset before rollback: switch out-of-range unlocked settings (Creative Style, RAW File Type, Audio Signals, etc.) back to stock values before rolling back. See the checklist under [Rollback](#7-rollback).
- Firmware updates: installing an official Sony firmware update overwrites `/usr/lib/` and removes these patches.

## Safety rules

- There is no verified BootROM or fastboot recovery on the ZV-1. Run a dual-pass verified backup before writing anything to flash.
- Patch live-mmapped `/usr/lib/*.so` files in place only (unjournaled `ext2`, about 9.8 MiB free). Use POSIX `1<>` open-without-truncate; camera BusyBox `dd` has no `conv=notrunc`.
- Never pass `status=none` to camera BusyBox `dd`.
- Never run `ZAKE-Z`'s turnkey `en_2_unlock_ftp.py` or `en_4_restore.py` on a multi-modded camera.
- Never flash a pre-unlock `a5.p1.img` backup back to `/dev/nflasha5` while the 5 donor `.so` files are in `/usr/lib/`.

## Unlock steps (macOS arm64)

### 1. Host setup

```sh
brew install libusb
python3 -m venv .venv
.venv/bin/pip install pyusb 'pycryptodomex>=3.20,<4'
mkdir -p vendor
git clone --depth 1 https://github.com/ma1co/Sony-PMCA-RE.git vendor/Sony-PMCA-RE
git clone --depth 1 https://github.com/ZAKE-Z/sony-zv1-ftp-unlock.git vendor/sony-zv1-ftp-unlock
```

### 2. Probe and backup

1. Copy [scripts/probe_and_backup.sh](scripts/probe_and_backup.sh) to the root of an 8–32 GB FAT32 SD card with at least 6 GB free. The camera kernel has `vfat` built in, not `exfat`.
2. Prep the camera: full battery or AC power, `Power Save Start Time` set to longest/off, and `USB Connection` set to `Auto`. Plug it into the Mac over USB. If macOS mounts the card, unmount it with `diskutil unmountDisk /dev/diskN` without ejecting.
3. Open `serviceshell` (`sudo` is required on macOS so `libusb` can detach `IOUSBMassStorageDriver`):
   ```sh
   sudo ./scripts/open_serviceshell.sh
   ```
4. At `>`, read and save the 8 baseline Backup attributes:
   ```text
   bk r 0x01070316
   bk r 0x01071c54
   bk r 0x00a5000b
   bk r 0x00a5000c
   bk r 0x010708bf
   bk r 0x01070a5e
   bk r 0x00050088
   bk r 0x00050304
   ```
   Check that `0x01070316` is `54`, US stock `0x00a5000b`/`0x00a5000c` are `0a`/`0a`, `0x00050088` is `19 4d 00 00`, and `0x00050304` is `00 00 00 00`.
5. Enter `shell`, mount the FAT32 card, and run the probe and dual-pass backup. Expect about 20 minutes on a standard SD card for the two 1.8 GiB `/dev/nflasha` passes:
   ```sh
   mount -t vfat /dev/mmca1 /mnt && sh /mnt/probe_and_backup.sh && umount /mnt
   ```
6. Copy `/mnt/zv1bak/` off the SD card into `private/backups/zv1bak/` (gitignored). Confirm all 5 stock `.so` hashes match the table below and all `p1`/`p2` partition hashes match bit-for-bit.

### 3. Extract donor libraries and build manifests

1. Download the two official Sony updaters into `firmware/` (gitignored). Never run them against the ZV-1:
   - `https://di.update.sony.net/IMT/Update_ILCE7M3V401.exe` (SHA-256 `ff33440ddf27d9eb6c5869789d396dce7401e8529d84b800c8fd8dd13ef6568f`)
   - `https://di.update.sony.net/IMT/Update_ILCE7CV200.exe` (Sony sometimes re-wraps the outer installer; internal firmware ID `0x91030019` and every extracted `.so` SHA-256 are checked strictly)
2. Extract and hash-verify the 5 donor `.so` libraries into `private/donors/`:
   ```sh
   .venv/bin/python scripts/extract_donors.py
   ```
   This checks internal camera model ID, firmware version, and every `.so` SHA-256 against `firmware_sources.json`, so it works even if Sony re-wraps the outer a7C installer.
3. The repo already includes `manifests/unlock_forward.{json,tsv}` and `manifests/unlock_rollback.{json,tsv}` (5 files, 96 patch sites). Run this to regenerate and verify them against your own stock backups:
   ```sh
   .venv/bin/python scripts/build_manifests.py
   ```

### 4. SD-card dry run (optional)

Copy `scripts/apply_inplace.sh`, `manifests/unlock_forward.tsv`, `manifests/unlock_rollback.tsv`, and `private/donors/` to the root of your FAT32 SD card. Inside `serviceshell` → `shell`:

```sh
mount -t vfat /dev/mmca1 /mnt
rm -rf /mnt/dryrun && mkdir -p /mnt/dryrun && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox cp "/usr/lib/$f" "/mnt/dryrun/$f"; done
sh /mnt/apply_inplace.sh /mnt/dryrun /mnt/unlock_forward.tsv
sh /mnt/apply_inplace.sh /mnt/dryrun /mnt/unlock_rollback.tsv
rm -rf /mnt/dryrun
```

Both passes should print `ALL PASS (5 file(s), 96 patch site(s))`.

### 5. Apply to the camera

1. At the `serviceshell` `>` prompt, write, save, and read back the 3 US `UC2` Wi-Fi Backup attributes plus `0x00050304` (`BKID_IMAGING_DATSZ_RAW_UNCOMPRESS` = `39,474 KiB` so the remaining-shots counter is accurate for Uncompressed RAW):
   ```text
   bk w 0x00a5000b 12
   bk w 0x00a5000c 19
   bk w 0x01071c54 01
   bk w 0x00050304 32 9a 00 00
   bk s
   bk r 0x00a5000b
   bk r 0x00a5000c
   bk r 0x01071c54
   bk r 0x00050304
   bk r 0x01070316
   ```
   Confirm the readback values are `12`, `19`, `01`, `32 9a 00 00`, and `54`.
2. Enter `shell`, mount `/mnt`, remount `/usr` read-write, copy the 5 donors (`0555`, `fsync`, SHA-256 check), apply `manifests/unlock_forward.tsv`, restore `0555`, sync, and remount `/usr` read-only:
   ```sh
   mount -t vfat /dev/mmca1 /mnt
   /bin/busybox mount -o remount,rw /usr && /bin/busybox grep ' /usr ' /proc/mounts
   for f in libInfraFtpClient.so libInfraCertificate.so libcurl.so.4 libssh2.so.1 libnss_dns.so.2; do /bin/busybox cp "/mnt/donors/$f" "/usr/lib/$f" && /bin/busybox chmod 0555 "/usr/lib/$f" && /bin/busybox fsync "/usr/lib/$f"; done && /bin/busybox sha256sum /usr/lib/libInfraFtpClient.so /usr/lib/libInfraCertificate.so /usr/lib/libcurl.so.4 /usr/lib/libssh2.so.1 /usr/lib/libnss_dns.so.2
   for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0755 "/usr/lib/$f"; done && sh /mnt/apply_inplace.sh /usr/lib /mnt/unlock_forward.tsv && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0555 "/usr/lib/$f"; done
   /bin/busybox sync && /bin/busybox mount -o remount,ro /usr && /bin/busybox sync && /bin/busybox grep ' /usr ' /proc/mounts && /bin/busybox umount /mnt
   ```
3. Clear the `WBI1` header on `/dev/nflasha5` (first 512 B only, once on a stock ZV-1). First confirm the SHA-256 matches the first 512 B of your backed-up `a5.p1.img`:
   ```sh
   /bin/busybox dd if=/dev/nflasha5 bs=512 count=1 | /bin/busybox sha256sum
   ```
   If it matches, zero the first 512 B, check that the new hash is `076a27c79e5ace2a3d47f9dd2e83e4ff6ea8872b3c2218f66c92b89b55f36560`, and reboot:
   ```sh
   /bin/busybox dd if=/dev/zero of=/dev/nflasha5 bs=512 count=1 && /bin/busybox sync && /bin/busybox dd if=/dev/nflasha5 bs=512 count=1 | /bin/busybox sha256sum
   /bin/busybox reboot
   ```

### 6. Verify on the camera

- Superior Auto: press `MODE`, switch to `P`, then press `MODE` → `Intelligent Auto` and confirm the green/gold (`iAuto+`) popup appears.
- ISO AUTO Min. SS: Camera 1, Page `7/12` (Exposure) should list 6 items with 26 Min. SS values up to `1/32000`. Take two A-mode + ISO AUTO shots at different floors and confirm shutter speed and ISO compensate.
- FTP Transfer: the Network tab should show FTP Transfer, 9 server slots, and the status icon. Add a server in the camera menu and push a JPEG and a RAW (`.ARW`).
- 5 GHz Wi-Fi: Network → Wi-Fi Settings → Wi-Fi Frequency Band should show `2.4 GHz` / `5 GHz`. Connect to a 5 GHz network or hotspot.
- 13 Creative Styles: in P/A/S/M mode, check that all 13 styles appear and that Neutral, Clear, Deep, and Light actually change JPEG rendering.
- Audio Signals: Camera 2, Page `9/9` should include `Off (shutter)` and `On (other than shutter)`.
- Exposure and metering extras: Camera 1, Page `8/12` should list `Spot Metering Link`, `AEL w/ shutter`, and `Exposure Std. Adjust` (6 items total).
- Display Quality: Camera 2, Page `9/9` should list `Display Quality` (`High` / `Standard`) below `Audio signals` and `Write Date`.
- Copyright Info: Setup, Page `6/6` should show `Copyright Info`.
- Silent NTSC/PAL startup: `NTSC/PAL Selector` should remain in Setup; switching to PAL and rebooting should boot without the `"Running on PAL."` warning.
- Anti-Flicker Shoot (untested on hardware): Camera 2, Page `5/9` (`Shutter/SteadyShot`) should show `Anti-Flicker Shoot` (`Off` / `On`) below `SteadyShot`. Set `Shutter Type` to `Mechanical Shut.` in P/A/S/M still mode and test under flickering 50/60 Hz lighting.
- Priority Set in AF-S / AF-C (untested on hardware): Camera 1, Page `6/12` should list 6 items ending with `Priority Set in AF-S` and `Priority Set in AF-C` (`AF` / `Release` / `Balanced Emphasis`).
- Shutter AWB Lock, Exposure Step & AF Frame Move Amt (untested on hardware): Camera 1, Page `10/12` should list 4 items: `Soft Skin Effect`, `Shutter AWB Lock`, `Exposure Step` (`0.3 EV` / `0.5 EV`), and `AF Frame Move Amt` (`Standard` / `Large`).
- Save/Load Settings & Write Serial Number (untested on hardware): Setup, Page `6/6` should list 4 items: `Setting Reset`, `Copyright Info`, `Save/Load Settings`, and `Write Serial Number` (`On` / `Off`).
- Cont. Shoot. Length (confirmed with Compressed RAW): Camera 2, Page `5/9` should list 5 items ending with `Anti-Flicker Shoot` and `Cont. Shoot. Length` (`Always Display` / `Shoot Only Display` / `Not Displayed`). The bar shows on the left edge in Continuous Drive Mode once `0x5d8394` is patched.
- RAW File Type (40–42 MB `.ARW` confirmed): Camera 1, Page `2/12` lists 4 items ending with `RAW File Type` (`Compressed` / `Uncompressed`). Setting Backup `0x00050304` to `32 9a 00 00` (`39,474 KiB`) fixes the remaining-shots estimate after a power-cycle. Verify `Cont. Shooting: Hi` is greyed out when `Uncompressed` is selected (`Mid` and `Lo` remain selectable), and `RAW File Type` is greyed out when `Cont. Shooting: Hi` is selected.

### 7. Rollback

#### Before you start (settings checklist)

Reset any unlocked setting that could leave an out-of-range or hidden value active after rollback:

- [ ] **Creative Style** (Camera 1, Page `9/12`): set to `Standard`. The stock menu only covers 7 styles, so leaving it on Neutral, Clear, Deep, or Light puts the index out of range.
- [ ] **RAW File Type** (Camera 1, Page `2/12`): set to `Compressed`.
- [ ] **Audio signals** (Camera 2, Page `9/9`): set to `On` or `Off` (not `Off (shutter)` or `On (other than shutter)`).
- [ ] **Display Quality** (Camera 2, Page `9/9`): set to `Standard` so it does not stay stuck on higher power draw.
- [ ] **Anti-Flicker Shoot** (Camera 2, Page `5/9`): set to `Off`.
- [ ] **Shutter AWB Lock / Exposure Step / AF Frame Move Amt** (Camera 1, Page `10/12`): set to `Off`, `0.3 EV`, and `Standard`.
- [ ] **Cont. Shoot. Length** (Camera 2, Page `5/9`): set to `Not Displayed`.
- [ ] **Write Serial Number** (Setup, Page `6/6`): set to `Off`.
- [ ] **Priority Set in AF-S / AF-C** (Camera 1, Page `6/12`): set both back to stock defaults (`AF` for AF-S, `Balanced Emphasis` for AF-C).
- [ ] **ISO AUTO Min. SS** (Camera 1, Page `7/12`): set to `Standard`.
- [ ] **Spot Metering Link / AEL w/ shutter / Exposure Std. Adjust** (Camera 1, Page `8/12`): set to `OFF`, `Auto`, and `0` (all modes).
- [ ] **Wi-Fi Frequency Band** (Network → Wi-Fi Settings): set to `2.4 GHz` before reverting the `0x01071C54` and `0x00A5000B/C` Backup attributes.
- [ ] **FTP Transfer** (Network): turn off `FTP Function` if it is enabled.
- [ ] **NTSC/PAL Selector** (Setup): optionally switch back to `NTSC` (the startup warning comes back after rollback).
- [ ] **Copyright Info** (Setup, Page `6/6`): clear or leave as desired.
- [ ] **Power and SD card**: charge the battery fully (or use AC power) and copy [scripts/apply_inplace.sh](scripts/apply_inplace.sh) and [manifests/unlock_rollback.tsv](manifests/unlock_rollback.tsv) to the root of your FAT32 SD card.

#### Step 1: Revert the 5 patched libraries and remove the 5 donor `.so` files

Open `sudo ./scripts/open_serviceshell.sh`, type `shell`, and mount the SD card:

```sh
mount -t vfat /dev/mmca1 /mnt
/bin/busybox mount -o remount,rw /usr && /bin/busybox grep ' /usr ' /proc/mounts
for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0755 "/usr/lib/$f"; done && sh /mnt/apply_inplace.sh /usr/lib /mnt/unlock_rollback.tsv && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0555 "/usr/lib/$f"; done
```

Confirm the script prints `ALL PASS (5 file(s), 96 patch site(s))`. Then delete the 5 donor libraries, check all 5 stock hashes, sync, and remount `/usr` read-only:

```sh
/bin/busybox rm /usr/lib/libInfraFtpClient.so /usr/lib/libInfraCertificate.so /usr/lib/libcurl.so.4 /usr/lib/libssh2.so.1 /usr/lib/libnss_dns.so.2
/bin/busybox sha256sum /usr/lib/viewUnified8.so /usr/lib/libObj.so /usr/lib/viewUnified4.so /usr/lib/viewUnified2.so /usr/lib/CautionConfig.so
/bin/busybox sync && /bin/busybox mount -o remount,ro /usr && /bin/busybox sync && /bin/busybox grep ' /usr ' /proc/mounts && /bin/busybox umount /mnt
```

Verify every printed SHA-256 matches the Stock column in [Reference SHA-256 hashes](#reference-sha-256-hashes).

#### Step 2: Restore the 3 US stock Backup attributes

Type `exit` to return to the `>` prompt, restore and save the attributes, and read them back:

```text
bk w 0x00a5000b 0a
bk w 0x00a5000c 0a
bk w 0x01071c54 00
bk w 0x00050304 00 00 00 00
bk s
bk r 0x00a5000b
bk r 0x00a5000c
bk r 0x01071c54
bk r 0x00050304
bk r 0x01070316
```

Confirm the readback values are `0a`, `0a`, `00`, `00 00 00 00`, and `54`.

#### Step 3: Reboot and verify

Enter `shell` and run `/bin/busybox reboot` (or power-cycle the camera). Confirm the camera boots cleanly to the stock menus and that the unlocked items are gone.

#### Step 4 (Optional): Restore `WBI1` fast cold boot (`/dev/nflasha5`)

Only do this after Steps 1–3 succeed, all 5 stock hashes match, and all 5 donor `.so` files are deleted. Never restore `a5.p1.img` while any patched or donor `.so` file is still in `/usr/lib/`.

Copy your backed-up `a5.p1.img` to `/mnt/zv1bak/a5.p1.img` on the FAT32 SD card. In `serviceshell` → `shell`:

```sh
mount -t vfat /dev/mmca1 /mnt
/bin/busybox dd if=/mnt/zv1bak/a5.p1.img of=/dev/nflasha5 bs=512 count=1 && /bin/busybox sync
/bin/busybox dd if=/dev/nflasha5 bs=512 count=1 | /bin/busybox sha256sum
/bin/busybox dd if=/mnt/zv1bak/a5.p1.img bs=512 count=1 | /bin/busybox sha256sum
/bin/busybox umount /mnt && /bin/busybox reboot
```

Confirm both SHA-256 outputs match before rebooting.

#### What not to do

- Do not run `ZAKE-Z`'s `en_4_restore.py` on a multi-modded camera.
- Do not delete and re-copy live `/usr/lib/*.so` files; revert them in place with `apply_inplace.sh`.
- Do not pull the battery or USB cable while writing to `/usr` or `/dev/nflasha5`.

## Reference SHA-256 hashes

| File | Stock SHA-256 | Unlocked SHA-256 |
|---|---|---|
| `/usr/lib/viewUnified8.so` | `16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128` | `94d278be3a343fa825746cbfc2365ab62e658b17b7fb50bb6c2556460d53edf3` |
| `/usr/lib/libObj.so` | `49fd771830f5efc27d79ebef965eeadf68dad6fcae4b22710ed7b4af1350068d` | `6f054bbb183667b462ad544aa16cd01436dbaf804b174f40d24c00cf87f86f11` |
| `/usr/lib/viewUnified4.so` | `acec670d203e7d847514493becc727714af65477e61897d224d0d4c394eaa4fb` | `52486f978642050ca1d91ec31d622243afcd1b9d0c9ff929e878d29f4228d4be` |
| `/usr/lib/viewUnified2.so` | `6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e` | `a900d06bccdb05c682c7ac28cf81e18c3496ed85260391dcd38583e77b5dcc5d` |
| `/usr/lib/CautionConfig.so` | `5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a` | `92a7151b1bda7043c0ffdf83b1a89aa2c71ff51d07525c13714c731e19bc50f2` |

## Files in this repo

- [docs/US_ZV1_FINDINGS.md](docs/US_ZV1_FINDINGS.md): US ZV-1 2.01 system notes, Backup attributes, derived offsets, and donor hashes
- [docs/HIDDEN_FEATURES_AUDIT.md](docs/HIDDEN_FEATURES_AUDIT.md): 6-model BIONZ X menu audit and 4-layer feasibility notes
- [scripts/open_serviceshell.sh](scripts/open_serviceshell.sh): macOS arm64 launcher for `pmca-console.py serviceshell`
- [scripts/probe_and_backup.sh](scripts/probe_and_backup.sh): read-only flash probe and dual-pass SD backup (BusyBox-safe)
- [scripts/extract_donors.py](scripts/extract_donors.py): extracts and SHA-256 verifies the 5 FTP donor libraries into `private/donors/`
- [scripts/build_manifests.py](scripts/build_manifests.py): builds and checks the forward and rollback manifests against `orig_libs`
- [scripts/apply_inplace.sh](scripts/apply_inplace.sh): POSIX `1<>` in-place patcher (ZV-1 BusyBox and macOS)
- [manifests/unlock_forward.json](manifests/unlock_forward.json) / [manifests/unlock_rollback.json](manifests/unlock_rollback.json): forward and rollback manifests (JSON and TSV)

## Credits

- [Shangjin-Xiao/zv1-superior-auto-unlock-notes](https://github.com/Shangjin-Xiao/zv1-superior-auto-unlock-notes) (Superior Auto coexistence notes)
- [Shangjin-Xiao/zv1-minss-ftp-unlock-notes](https://github.com/Shangjin-Xiao/zv1-minss-ftp-unlock-notes) (ISO AUTO Min. SS and FTP notes)
- [Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes](https://github.com/Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes) (5 GHz Wi-Fi notes, CN ZV-1 2.01)
- [ZAKE-Z/sony-zv1-ftp-unlock](https://github.com/ZAKE-Z/sony-zv1-ftp-unlock) (FTP patch catalog and donor extraction)
- [dino2048/ZV-E10-5GHz-WiFi-Unlock](https://github.com/dino2048/ZV-E10-5GHz-WiFi-Unlock) (`docs/regions.md` region templates)
- [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) (USB service shell)
