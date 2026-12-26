# US Sony ZV-1 (firmware 2.01) findings

Probe results, shell notes, and verified offsets from a stock US-model Sony ZV-1 on firmware 2.01 (`29114_04.2021031701`). Device-unique partition and `Backup.bin` hashes are left out on purpose.

## System

- Model / region: Sony ZV-1 (US)
- Firmware: 2.01 (`29114_04.2021031701`)
- Kernel: `Linux (none) 3.0.27_nl-rt106+ #1 SMP PREEMPT RT Wed Mar 17 04:03:59 JST 2021 armv7l GNU/Linux`
- BusyBox: `v1.29.3 (2018-12-07 16:14:33 JST)`
- Partitions: `/usr` is `/dev/nflasha15` (unjournaled `ext2`, read-only by default, about 9.8 MiB free). The WBI snapshot lives on `/dev/nflasha5` (60 MiB, `WBI1` magic).

## macOS and camera shell notes

- Run `sudo scripts/open_serviceshell.sh` on macOS arm64 so `libusb` can detach `IOUSBMassStorageDriver`. If you hit `USBTimeoutError [Errno 60]`, power-cycle the camera and wait ~3 s for `USB Mode Mass Storage`. Pulling the SD card avoids macOS Spotlight contention when you don't need `/mnt`.
- Switching from USB Mass Storage into service mode unmounts the SD card. Its partition device node is `/dev/mmca1`.
- The kernel has `vfat` built in and no in-kernel `exfat`. Use an 8–32 GB FAT32 card and mount it with:
  ```sh
  mount -t vfat /dev/mmca1 /mnt
  ```
- BusyBox applets present: `ash`, `basename`, `cat`, `chmod`, `cmp`, `cp`, `cut`, `dd`, `echo`, `fsync`, `grep`, `ls`, `md5sum`, `mkdir`, `mount`, `mv`, `rm`, `sed`, `sh`, `sha256sum`, `sync`, `umount`, `uname`, `wc`, `xxd`.
- Absent: `df`, `awk`, `od`, `which`, `tee`, and `command -v`.
- `xxd -p` in BusyBox `v1.29.3` pads output with trailing spaces, so trim or loop over tokens instead of comparing quoted output directly.

## US Backup attributes and Wi-Fi profiles

| Attribute | US stock | Unlocked (`UC2`) | Notes |
|---|---|---|---|
| `0x01070316` | `54` | `54` (read-only) | Menu selector byte (same `0x54` as CN ZV-1 2.01) |
| `0x00A5000B` | `0a` (`XR/84`) | `12` (`XR/139`) | AP Wi-Fi calibration profile (`88600 UC2`) |
| `0x00A5000C` | `0a` (`XR/84`) | `19` (`XR/146`) | STA Wi-Fi calibration profile (`88600 UC2`) |
| `0x01071C54` | `00` | `01` | Wi-Fi Frequency Band menu switch |
| `0x010708BF` | `03` | `03` (unchanged) | Baseline value |
| `0x01070A5E` | `06` | `06` (unchanged) | Baseline value |
| `0x00050088` | `19 4d 00 00` | `19 4d 00 00` (read-only) | `BKID_IMAGING_DATSZ_RAW`: compressed RAW estimate (`19,737 KiB`) |
| `0x00050304` | `00 00 00 00` | `32 9a 00 00` | `BKID_IMAGING_DATSZ_RAW_UNCOMPRESS`: uncompressed RAW estimate (`39,474 KiB` = `2 × 0x00050088`, matching a7C's exact `2×` ratio) |

Scanning the full-NAND backup (`all.p1.img`) offline confirmed all 26 `XR` NVRAM profiles (`XR/75..89` and `XR/137..147`) are already onboard, including `XR/84`, `XR/139`, and `XR/146`.

## Library SHA-256 hashes

| Path | Size (B) | Stock SHA-256 | Unlocked SHA-256 | Changes |
|---|---:|---|---|---|
| `/usr/lib/viewUnified8.so` | 274,480 | `16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128` | `94d278be3a343fa825746cbfc2365ab62e658b17b7fb50bb6c2556460d53edf3` | Superior Auto (1 site, 4 B) |
| `/usr/lib/libObj.so` | 21,337,808 | `49fd771830f5efc27d79ebef965eeadf68dad6fcae4b22710ed7b4af1350068d` | `6f054bbb183667b462ad544aa16cd01436dbaf804b174f40d24c00cf87f86f11` | FTP (6 sites, 153 B) |
| `/usr/lib/viewUnified4.so` | 3,200,544 | `acec670d203e7d847514493becc727714af65477e61897d224d0d4c394eaa4fb` | `52486f978642050ca1d91ec31d622243afcd1b9d0c9ff929e878d29f4228d4be` | FTP + DNS UI (3 sites, 436 B) |
| `/usr/lib/viewUnified2.so` | 13,572,428 | `6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e` | `a900d06bccdb05c682c7ac28cf81e18c3496ed85260391dcd38583e77b5dcc5d` | FTP icon, Min. SS, Creative Style, Cont. Shoot. Length HUD gate, 2-way `Cont. Hi` ↔ `Uncompressed RAW` greyout, extra menu pages (incl. Anti-Flicker Shoot, AF-S/AF-C Priority, Shutter AWB Lock, Exposure Step, Save/Load Settings, RAW File Type, Write Serial Number, Cont. Shoot. Length, AF Frame Move Amt), NTSC/PAL warning silence (60 sites, 267 B) |
| `/usr/lib/CautionConfig.so` | 16,453,532 | `5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a` | `92a7151b1bda7043c0ffdf83b1a89aa2c71ff51d07525c13714c731e19bc50f2` | FTP menu, 5 GHz, Creative Style, Audio Signals (26 sites, 360 B) |

## Donor libraries (`0555` in `/usr/lib/`)

| File | Size (B) | Source firmware | SHA-256 |
|---|---:|---|---|
| `libInfraFtpClient.so` | 130,988 | a7 III 4.01 (patched via `catalog.json` plan) | `ffaee2b2cd4ae857690068d2a858d76d0f92614739cbb6a6e1d1f3a069a8c6a4` |
| `libInfraCertificate.so` | 12,420 | a7C 2.00 | `f7de1cf959a8fcf5e027ad2c50863fe5cffa8198a0e567b2d4fd4e78f6b6f9a2` |
| `libcurl.so.4` | 364,820 | a7C 2.00 | `aaedea2eedbd600c6ba0e0df5ba288aaa241f8bf256c04035356e9f4adddf77a` |
| `libssh2.so.1` | 114,004 | a7C 2.00 | `fe9a7387fe87c39c371ed1137051081b1932cdf8072540e65e1cd243483fa1bd` |
| `libnss_dns.so.2` | 22,192 | a7C 2.00 (`nflasha7`) | `ccd39668dbe4441076bda7053dd69762a72fe26ee12746adb2e6b701177b7d1e` |

Sony's `Update_ILCE7CV200.exe` returned a re-wrapped outer installer SHA-256 (`a4000cee…`) instead of `801af0fa…`, but its internal `Sony a7C (ILCE-7C) 2.00` firmware image and all 4 extracted `.so` files matched `firmware_sources.json` and `catalog.json` bit-for-bit.

## Derived offsets

### ISO AUTO Min. SS (`viewUnified2.so`, 8 sites / 13 B)

This retargets exposure menu constructor `ctor@0x2f2a2c` (`cnt=5 → 6`) from `0x00b90294` to the borrowed 6-slot relocation array at `0x00b8a89c..0x00b8a8b0`. It matches the published hash `47cea9e2da31dfce7a2e0955f2dc8725df77f47f348829692f319659aea98d73` (and `6f7c719f8d3828c690843c326b564fbd33f8c95e4f624421f59f61989c54b82f` with FTP icon byte `0x791a84: 03 → 07`).

| Offset | Len | Old | New | Role |
|---|---:|---|---|---|
| `0x16b2b5` | 2 | `1303` | `9c06` | slot 1: `ISOSensitivity` |
| `0x16b46d` | 2 | `c802` | `0606` | slot 2: `ISO_Auto_Min_Shutter_Speed_Menu` |
| `0x16b6fd` | 2 | `d306` | `9903` | slot 3: `NDFilter` |
| `0x16c0ed` | 1 | `ee` | `e9` | slot 0: `ExposureCompensation` |
| `0x16c29d` | 2 | `5101` | `0b04` | slot 4: `MeteringMode` |
| `0x16c3e5` | 1 | `b9` | `63` | slot 5: `FaceDetectionInMulti` |
| `0x2f2fdc` | 2 | `58d8` | `607e` | literal pool ptr `0x00b90294 → 0x00b8a89c` |
| `0x2f2a2c` | 1 | `05` | `06` | `movs r2, #5 → #6` (write last; rollback first) |

### 13 BIONZ X Creative Styles (two gates)

1. `CautionConfig.so` `0xac82c8` (`2e → 33`): the `tbb` jump-table entry in `CmnViewSettingNodeCreativeStyle::_getSubNode()` (`0xac8258`) for `0x01070316=0x54`. Switches from `Type05` (7 styles) to `Type06` (13 styles).
2. `viewUnified2.so` `0x865f8a` (`71f551f9 → 032000bf`): `ViewCreativeStyle` filters the visible list using the return value of `bl 0x5d7230`. Replacing it with `movs r0, #3; nop` shows all 13 styles (`0..12`: Standard, Vivid, Neutral, Clear, Deep, Light, Portrait, Landscape, Sunset, NightScene, Autumnleaves, B/W, and Sepia).

### Audio Signals (`CautionConfig.so`, 1 site / 1 B)

`0xcb06ec` (`3b → 45`) in `CmnViewSettingNodeSetupAudioSignals::_getSubNode()` (`0xcb0680`) switches the `0x01070316=0x54` jump-table entry to expose `OffShutter` and `OnlyShutter`.

### Extra menu pages (`viewUnified2.so`, 44 sites / 79 B)

Each page retargets its constructor literal pool pointer to an unused `R_ARM_ABS32` relocation array and updates the `movs r2, #cnt` count byte last (and reverts it first on rollback):

| Menu page | Ctor offset | Lit offset | Count | Borrowed array | Added items |
|---|---|---|---:|---|---|
| Camera 1, Page `2/12` | `0x2f2978` | `0x2f2fa0` | `3 → 4` | `0x00b8d5c0` | `RawFileType` |
| Camera 1, Page `6/12` | `0x2f2a08` | `0x2f2fd0` | `4 → 6` | `0x00b8a874` | `StillPrioritySetupAFS`, `StillPrioritySetupAFC` |
| Camera 1, Page `8/12` | `0x2f2a50` | `0x2f2fe8` | `3 → 6` | `0x00b8ae94` | `SpotMeteringLink`, `AelWShutter`, `ExposureStandard` |
| Camera 1, Page `10/12` | `0x2f2a98` | `0x2f3000` | `1 → 4` | `0x00b8a88c` | `AwbLockShutter`, `CustomExposureStep`, `AFFrameMoveAmt` |
| Camera 2, Page `5/9` | `0x2f2b94` | `0x2f3054` | `3 → 5` | `0x00b8d43c` | `AntiFlickerShoot`, `ContShootRemain` |
| Camera 2, Page `9/9` | `0x2f2c24` | `0x2f3084` | `2 → 3` | `0x00b8a868` | `LCDQuality` (shown as `Display Quality` in English) |
| Setup, Page `6/6` | `0x2f3204` | `0x2f3d14` | `1 → 4` | `0x00b8dc1c` | `CopyrightInformation`, `SavingAndReadingCameraSetting`, `WriteSerialNumber` |

### Uncompressed RAW shot-count quirk (`libmprctrl.so`)

When `RAW File Type` is set to `Uncompressed`, the ZV-1 writes 40–42 MB `.ARW` files (about 2× compressed). The remaining-shots estimator (`CalcStillRemainNormal` in `libObj.so` via `MprCtrl::GetStillRecInfo` in `libmprctrl.so`) reads `BKID_IMAGING_DATSZ_RAW_UNCOMPRESS` (`0x00050304`) instead of `BKID_IMAGING_DATSZ_RAW` (`0x00050088`). Because Sony did not ship `Uncompressed` on the ZV-1, that estimate is not populated with a ~40 MB size, so the HUD reads high (e.g. `8k+` instead of `~3k` on a 128 GB card).

### Cont. Shoot. Length HUD gate (`viewUnified2.so`, 1 site / 4 B)

`0x5d8394` (`044b054a → 01207047`, `movs r0, #1; bx lr`) overrides `MDT_0091_07_CONTINUOUS_SHOOTING_REMAINING_DISPLAY()`, which reads `FeatureManager::TARGET_SETS_val[+0x180]` (`0` on ZV-1) and gates both `ACT_IconContShootRemain` (`0x70770e`) and `PAS_ShootRemainIndicator` (`0x81e114`).

### Two-way `Cont. Hi` ↔ `Uncompressed RAW` greyout (`viewUnified2.so`, 3 sites / 160 B)

With `RAW File Type = Uncompressed` (~40–42 MB `.ARW`), `Single` and `Cont. Shooting: Lo` run without hanging. `Cont. Shooting: Mid` handles short bursts, but holding it until the RTOS ring buffer fills (`IMG:ringBufferWrapper` / `m_rawCountMax` in `av-cam.bin`) slows and can freeze live view until a battery pull. `Cont. Shooting: Hi` deadlocks quickly. Because `m_rawCountMax` and `ExecRawDevHandler` live in bare-metal `av-cam.bin` with no BootROM recovery, we left `av-cam.bin` alone and added a two-way greyout in the dead code cave after `0x3ddb74` (`bx lr; nop`):

- `0x3ddb78` (152 B): shared `query_param(cat, param_id)` helper plus both trampolines (`0x3ddbba` and `0x3ddbe0`).
- `0x6add96` (`DriveMode::isValueGrayedOut`, `90b583b0 → 2ff510bf`): greys out `Cont. Shooting: Hi` (`r1 == 4`) when `RawFileType` (`0x70`/`0x2bb`) is `Uncompressed` (`1`). Leaves `Mid` (`3`) and `Lo` (`2`) enabled.
- `0x6ecaf2` (`RawFileType::isGrayedOut`, `80b582b0 → f1f475b8`): greys out `RAW File Type` when `DriveMode` (`0x0c`/`0x166`) is Continuous (`1`) and `ContSpeed` (`0x0c`/`0x168`) is `Hi` (`2`).

`ShootTimingDisp` was tested on hardware and removed from the manifests: the ZV-1 is not blackout-free (`MDT_7201_01_BLACKOUT_LESS_CONT_SHOOTING()` is `0`), so `On: Type 1–6` still showed normal blackout frames.

*(Known UI quirk: the greyed-out popup shows Sony's generic `"This function is currently disabled."` Built-in strings `"Invalid with this drive mode."` and `"Invalid with this image quality setting."` exist in `string_english.uxc` if a future `getValueCaution`/`getCaution` hook is added.)*

### NTSC/PAL startup warning silence (`viewUnified2.so`, 2 sites / 6 B)

Both functions are `void` startup caution checks that read Backup `0x01070148` (`palNtscSelector`) and `0x010704fd`, then raise caution IDs `0x89e` (`"Running on PAL."`) or `0xe87` (`"Running on NTSC."`). Returning immediately silences the warning while leaving `0x01070148` and `NTSC/PAL Selector` in Setup untouched:

| Offset | Len | Old | New | Function / role |
|---|---:|---|---|---|
| `0x3ddb74` | 4 | `2de9f041` | `704700bf` | `ViewRootRemote` / `ViewRootPowerSw` (`bx lr; nop`) |
| `0x3debb4` | 2 | `f0b5` | `7047` | `ViewRootSelector` (`bx lr`) |

## WBI (`/dev/nflasha5`) behavior and tradeoff

On a stock ZV-1, `/dev/nflasha5` holds a `WBI1` warm-boot RAM snapshot. Both battery pulls and `/bin/busybox reboot` restore Sony's factory-booted `im.elf` from it, which hides `/usr/lib/*.so` patches. Zeroing only the first 512 bytes of `/dev/nflasha5` (`8d2eb8edf9c5398fcd44cc5a68cbdb17ee9501aaedc252dd3b13964ba4985529` → `076a27c79e5ace2a3d47f9dd2e83e4ff6ea8872b3c2218f66c92b89b55f36560`) forces a real Linux cold boot so the patched libraries load.

- Short power off/on (minutes to hours, RAM self-refresh) stays instant (~0.5–1 s).
- Cold boot after a battery pull or about a day idle slows from ~0.5–1 s to ~3–5 s.
- There is no flash wear or runtime side effect, and daily use does not rebuild `WBI1`.
