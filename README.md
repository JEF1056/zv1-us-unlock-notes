# US Sony ZV-1 (Firmware 2.01) Unlock Notes — macOS Workflow

Productionized documentation, verified manifests, and safety-first POSIX scripts for unlocking **5 hidden features** in one stacked pass on a stock **US-model Sony ZV-1** running firmware **2.01** (`29114_04.2021031701`), executed from **macOS (Apple Silicon)**.

This repository contains **documentation, scripts, and patch manifests only** — no Sony firmware, shared libraries, backups, or device-specific dumps are committed.

## Unlocked Features (All 5 Hardware-Verified on US ZV-1 2.01)

1. **Superior Auto coexistence** (`viewUnified8.so`, 1 site / 4 B) — restores the 2-way Intelligent Auto (green) / Superior Auto (gold `iAuto+`) popup.
2. **ISO AUTO Min. SS** (`viewUnified2.so`, 8 sites / 13 B) — adds Min. SS (26 values up to `1/32000`) to Exposure page `7/12`.
3. **FTP Transfer (JPEG & RAW/ARW)** (5 donor `.so` libraries + patches across `libObj.so`, `viewUnified4.so`, `viewUnified2.so`, `CautionConfig.so`).
4. **5 GHz Wi-Fi (US `UC2`)** (`CautionConfig.so` `0xcafb00` + 3 Backup attributes: `0x00A5000B=12`, `0x00A5000C=19`, `0x01071C54=01`).
5. **13 BIONZ X Creative Styles** (`CautionConfig.so` `0xac82c8` + `viewUnified2.so` `0x865f8a`) — unlocks Standard, Vivid, Neutral, Clear, Deep, Light, Portrait, Landscape, Sunset, NightScene, Autumnleaves, B/W, and Sepia.

## Non-Negotiable Safety Rules

- **No verified BootROM/fastboot recovery** exists on the ZV-1. Complete a dual-pass verified backup before any write.
- **In-place writes only** on live-mmapped `/usr/lib/*.so` files (unjournaled `ext2`, ~9.8 MiB free). Use POSIX `1<>` open-without-truncate; camera BusyBox `dd` has no `conv=notrunc`.
- **Never** pass `status=none` to camera BusyBox `dd`.
- **Never** run `ZAKE-Z`'s turnkey `en_2_unlock_ftp.py` / `en_4_restore.py` on a multi-modded camera.
- **Never** flash a pre-unlock `a5.p1.img` backup back to `/dev/nflasha5` while the 5 donor `.so` files are installed in `/usr/lib/`.
- **WBI tradeoff:** Clearing the first 512 B of `/dev/nflasha5` (`WBI1` header) is required once on a stock ZV-1 so Linux loads the patched `/usr/lib/*.so` libraries. Short sleep/wake remains instant; cold boots after a battery pull or ~1+ day idle slow from ~0.5–1 s to ~3–5 s.

## End-to-End Unlock Guide (macOS arm64)

### 1. Host Setup

```sh
brew install libusb
python3 -m venv .venv
.venv/bin/pip install pyusb 'pycryptodomex>=3.20,<4'
mkdir -p vendor
git clone --depth 1 https://github.com/ma1co/Sony-PMCA-RE.git vendor/Sony-PMCA-RE
git clone --depth 1 https://github.com/ZAKE-Z/sony-zv1-ftp-unlock.git vendor/sony-zv1-ftp-unlock
```

### 2. Read-Only Probe & Dual-Pass Backup

1. Copy [scripts/probe_and_backup.sh](scripts/probe_and_backup.sh) to the root of an **8–32 GB FAT32** SD card (≥ 6 GB free; the camera kernel has built-in `vfat`, not `exfat`).
2. Prep the ZV-1: full battery or AC, `Power Save Start Time` = longest/off, `USB Connection` = `Auto`. Connect via USB.
   *(If macOS mounts the card, unmount it with `diskutil unmountDisk /dev/diskN` without ejecting.)*
3. Launch `serviceshell` (`sudo` is required on macOS so `libusb` can detach `IOUSBMassStorageDriver`):
   ```sh
   sudo ./scripts/open_serviceshell.sh
   ```
4. At `>`, record the 6 baseline Backup attributes:
   ```text
   bk r 0x01070316
   bk r 0x01071c54
   bk r 0x00a5000b
   bk r 0x00a5000c
   bk r 0x010708bf
   bk r 0x01070a5e
   ```
   Confirm `0x01070316` is `54` and US stock `0x00a5000b`/`0x00a5000c` are `0a`/`0a`.
5. Enter `shell`, mount the FAT32 card, and run the read-only probe + dual-pass backup (~20 min on a standard SD card for the two 1.8 GiB `/dev/nflasha` passes):
   ```sh
   mount -t vfat /dev/mmca1 /mnt && sh /mnt/probe_and_backup.sh && umount /mnt
   ```
6. Copy `/mnt/zv1bak/` off the SD card into `private/backups/zv1bak/` (gitignored). Confirm all 5 stock `.so` hashes match the table below and all `p1`/`p2` partition hashes match bit-for-bit.

### 3. Extract the 5 FTP Donor Libraries & Build Unified Manifests

1. Download the two official Sony updaters into `firmware/` (gitignored; **never** run them against the ZV-1):
   - `https://di.update.sony.net/IMT/Update_ILCE7M3V401.exe` (SHA-256 `ff33440ddf27d9eb6c5869789d396dce7401e8529d84b800c8fd8dd13ef6568f`)
   - `https://di.update.sony.net/IMT/Update_ILCE7CV200.exe` (Sony may re-wrap the outer installer; internal firmware ID `0x91030019` and every extracted `.so` SHA-256 are verified strictly)
2. Extract the 5 donor `.so` libraries into `private/donors/` using `vendor/sony-zv1-ftp-unlock/scripts/extract_firmware.py` (`extract_libraries` + `apply_patches`), verifying every SHA-256 against `catalog.json` (see [docs/US_ZV1_FINDINGS.md](docs/US_ZV1_FINDINGS.md#donor-libraries-0555-on-usrlib)).
3. Regenerate and verify the unified forward/rollback manifests against your stock backups:
   ```sh
   .venv/bin/python scripts/build_manifests.py
   ```
   Output: `manifests/unlock_forward.{json,tsv}` and `manifests/unlock_rollback.{json,tsv}` (5 files, 45 patch sites).

### 4. Stage & Dry-Run on SD Card (Optional Recommended Check)

Copy `scripts/apply_inplace.sh`, `manifests/unlock_forward.tsv`, `manifests/unlock_rollback.tsv`, and `private/donors/` to the root of your FAT32 SD card. Inside `serviceshell` → `shell`:

```sh
mount -t vfat /dev/mmca1 /mnt
rm -rf /mnt/dryrun && mkdir -p /mnt/dryrun && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox cp "/usr/lib/$f" "/mnt/dryrun/$f"; done
sh /mnt/apply_inplace.sh /mnt/dryrun /mnt/unlock_forward.tsv
sh /mnt/apply_inplace.sh /mnt/dryrun /mnt/unlock_rollback.tsv
rm -rf /mnt/dryrun
```

Both passes must print `ALL PASS (5 file(s), 45 patch site(s))`.

### 5. Live Apply (All 5 Features Stacked)

1. At the `serviceshell` `>` prompt, write, save, and verify the 3 US `UC2` Wi-Fi Backup attributes:
   ```text
   bk w 0x00a5000b 12
   bk w 0x00a5000c 19
   bk w 0x01071c54 01
   bk s
   bk r 0x00a5000b
   bk r 0x00a5000c
   bk r 0x01071c54
   bk r 0x01070316
   ```
   Confirm readback is `12`, `19`, `01`, `54`.
2. Enter `shell`, mount `/mnt`, remount `/usr` read-write, install the 5 donors (`0555` + `fsync` + SHA-256 check), apply `manifests/unlock_forward.tsv`, restore `0555`, sync, and remount `/usr` read-only:
   ```sh
   mount -t vfat /dev/mmca1 /mnt
   /bin/busybox mount -o remount,rw /usr && /bin/busybox grep ' /usr ' /proc/mounts
   for f in libInfraFtpClient.so libInfraCertificate.so libcurl.so.4 libssh2.so.1 libnss_dns.so.2; do /bin/busybox cp "/mnt/donors/$f" "/usr/lib/$f" && /bin/busybox chmod 0555 "/usr/lib/$f" && /bin/busybox fsync "/usr/lib/$f"; done && /bin/busybox sha256sum /usr/lib/libInfraFtpClient.so /usr/lib/libInfraCertificate.so /usr/lib/libcurl.so.4 /usr/lib/libssh2.so.1 /usr/lib/libnss_dns.so.2
   for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0755 "/usr/lib/$f"; done && sh /mnt/apply_inplace.sh /usr/lib /mnt/unlock_forward.tsv && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0555 "/usr/lib/$f"; done
   /bin/busybox sync && /bin/busybox mount -o remount,ro /usr && /bin/busybox sync && /bin/busybox grep ' /usr ' /proc/mounts && /bin/busybox umount /mnt
   ```
3. **Clear the `WBI1` header on `/dev/nflasha5` (first 512 B only, once on a stock ZV-1):**
   First confirm the pre-write SHA-256 matches the first 512 B of your backed-up `a5.p1.img`:
   ```sh
   /bin/busybox dd if=/dev/nflasha5 bs=512 count=1 | /bin/busybox sha256sum
   ```
   Only if it matches, zero the first 512 B, verify it equals `076a27c79e5ace2a3d47f9dd2e83e4ff6ea8872b3c2218f66c92b89b55f36560`, and reboot:
   ```sh
   /bin/busybox dd if=/dev/zero of=/dev/nflasha5 bs=512 count=1 && /bin/busybox sync && /bin/busybox dd if=/dev/nflasha5 bs=512 count=1 | /bin/busybox sha256sum
   /bin/busybox reboot
   ```

### 6. On-Camera Verification

- **Superior Auto:** Press `MODE`, switch to `P`, then press `MODE` → `Intelligent Auto` → confirm the 2-way green/gold (`iAuto+`) popup appears.
- **ISO AUTO Min. SS:** Camera 1, Page `7/12` (Exposure) shows 6 items with 26 Min. SS values up to `1/32000`. Verify two A-mode + ISO AUTO shots at different floors compensate shutter/ISO.
- **FTP Transfer:** Network tab shows FTP Transfer + 9 server slots + status icon. Configure a server via the in-camera menu and push both JPEG and RAW (`.ARW`).
- **5 GHz Wi-Fi:** Network → Wi-Fi Settings → Wi-Fi Frequency Band shows `2.4 GHz` / `5 GHz`. Connect to a 5 GHz SSID/hotspot.
- **13 Creative Styles:** In P/A/S/M mode, confirm all 13 styles appear and verify Neutral / Clear / Deep / Light change JPEG rendering.

### 7. Rollback

1. Switch **Creative Style back to `Standard`** in the camera menu before rolling back.
2. In `serviceshell` → `shell` with the SD card mounted:
   ```sh
   /bin/busybox mount -o remount,rw /usr
   for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0755 "/usr/lib/$f"; done && sh /mnt/apply_inplace.sh /usr/lib /mnt/unlock_rollback.tsv && for f in viewUnified8.so libObj.so viewUnified4.so viewUnified2.so CautionConfig.so; do /bin/busybox chmod 0555 "/usr/lib/$f"; done
   /bin/busybox rm /usr/lib/libInfraFtpClient.so /usr/lib/libInfraCertificate.so /usr/lib/libcurl.so.4 /usr/lib/libssh2.so.1 /usr/lib/libnss_dns.so.2
   /bin/busybox sync && /bin/busybox mount -o remount,ro /usr && /bin/busybox sync && /bin/busybox umount /mnt
   ```
3. Exit to `>` and restore the 3 US stock Backup attributes:
   ```text
   bk w 0x00a5000b 0a
   bk w 0x00a5000c 0a
   bk w 0x01071c54 00
   bk s
   ```
4. Reboot via `/bin/busybox reboot`.

## Reference Fingerprints (US ZV-1, Firmware 2.01)

| File | Stock SHA-256 | Unlocked SHA-256 |
|---|---|---|
| `/usr/lib/viewUnified8.so` | `16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128` | `94d278be3a343fa825746cbfc2365ab62e658b17b7fb50bb6c2556460d53edf3` |
| `/usr/lib/libObj.so` | `49fd771830f5efc27d79ebef965eeadf68dad6fcae4b22710ed7b4af1350068d` | `6f054bbb183667b462ad544aa16cd01436dbaf804b174f40d24c00cf87f86f11` |
| `/usr/lib/viewUnified4.so` | `acec670d203e7d847514493becc727714af65477e61897d224d0d4c394eaa4fb` | `52486f978642050ca1d91ec31d622243afcd1b9d0c9ff929e878d29f4228d4be` |
| `/usr/lib/viewUnified2.so` | `6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e` | `5b99250d6b30cc09ee77acea7299daa0787b85786210d8d885e379281c29d84f` |
| `/usr/lib/CautionConfig.so` | `5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a` | `3dd48305fdf77629b9b2d54f65cbb9b39dbf7cee1444c0ee3995e5e0886f90a1` |

## Documentation & Scripts

- [docs/US_ZV1_FINDINGS.md](docs/US_ZV1_FINDINGS.md) — Verified US ZV-1 2.01 system notes, Backup attributes, derived offsets, and donor hashes
- [scripts/open_serviceshell.sh](scripts/open_serviceshell.sh) — macOS arm64 launcher for `pmca-console.py serviceshell`
- [scripts/probe_and_backup.sh](scripts/probe_and_backup.sh) — Read-only flash probe & dual-pass SD backup (BusyBox-safe)
- [scripts/build_manifests.py](scripts/build_manifests.py) — Builds & verifies unified forward/rollback manifests against `orig_libs`
- [scripts/apply_inplace.sh](scripts/apply_inplace.sh) — Pure POSIX `1<>` in-place patcher (ZV-1 BusyBox & macOS compatible)
- [manifests/unlock_forward.json](manifests/unlock_forward.json) / [manifests/unlock_rollback.json](manifests/unlock_rollback.json) — Stacked 5-feature forward & rollback manifests (JSON + TSV)

## Credits & Upstream References

- [Shangjin-Xiao/zv1-superior-auto-unlock-notes](https://github.com/Shangjin-Xiao/zv1-superior-auto-unlock-notes) — Superior Auto coexistence notes
- [Shangjin-Xiao/zv1-minss-ftp-unlock-notes](https://github.com/Shangjin-Xiao/zv1-minss-ftp-unlock-notes) — ISO AUTO Min. SS & FTP notes
- [Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes](https://github.com/Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes) — 5 GHz Wi-Fi notes (CN ZV-1 2.01)
- [ZAKE-Z/sony-zv1-ftp-unlock](https://github.com/ZAKE-Z/sony-zv1-ftp-unlock) — FTP patch catalog & donor firmware extraction
- [dino2048/ZV-E10-5GHz-WiFi-Unlock](https://github.com/dino2048/ZV-E10-5GHz-WiFi-Unlock) — Region template reference (`docs/regions.md`)
- [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) — USB service shell
