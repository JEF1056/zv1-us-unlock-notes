# Sony ZV-1 (US, Firmware 2.01) Unlock Plan — macOS Workflow

## Approach

- **Track 1 (first)**: **Superior Auto** + **ISO AUTO Min. SS** + **FTP Transfer (JPEG & RAW)** — all fully reversible without touching `/dev/nflasha5` (WBI).
- **Track 2 (deferred)**: **5 GHz Wi-Fi** — evaluated after Phase 0 reads the live US Backup attributes (`0x01070316`, `0x00A5000B`, `0x00A5000C`, `0x01071C54`) and confirms a safe rollback path.
- **Host OS**: macOS arm64 using `Sony-PMCA-RE` (`pmca-console.py serviceshell`) with Homebrew `libusb` (`DYLD_LIBRARY_PATH=/opt/homebrew/lib`).
- **Workspace**: `/Users/jfan/Documents/GitHub/zv1-us-unlock-notes/` (gitignored `private/`, `vendor/`, `firmware/`, `*.img`, `*.bin`, `*.so`, `*.exe`).

## Reference Fingerprints (Firmware 2.01 / `29114_04.2021031701`)

| File | Role | Stock SHA-256 | Target SHA-256 |
|---|---|---|---|
| `/usr/lib/viewUnified8.so` (274,480 B) | Superior Auto (4 B at `0x352d8`: `ff f7 c9 bf` → `01 20 70 47`) | `16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128` | `94d278be3a343fa825746cbfc2365ab62e658b17b7fb50bb6c2556460d53edf3` |
| `/usr/lib/viewUnified2.so` | Min. SS (13 B, 8 sites — offsets unpublished upstream) + FTP icon (1 B) | `6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e` | Min. SS only: `47cea9e2da31dfce7a2e0955f2dc8725df77f47f348829692f319659aea98d73`<br/>Min. SS + FTP icon: `6f7c719f8d3828c690843c326b564fbd33f8c95e4f624421f59f61989c54b82f`<br/>FTP icon only: `44e67a527157…` (full hash in `vendor/sony-zv1-ftp-unlock/resources/catalog.json`) |
| `/usr/lib/CautionConfig.so` (16,453,532 B) | FTP (23 sites, 357 B) + later 5 GHz (1 B in jump table) | `5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a` | FTP only: `6a38e62d6a7e…` (full hash in `catalog.json`)<br/>CN 5 GHz only: `34ff075845b6b897ed6b0af7e310d209ea7d4eb8ac9afbcedcddabd45823367f` (do NOT assume for US) |
| `/usr/lib/libObj.so` | FTP (6 sites, 153 B) | `49fd771830f5…` (`catalog.json`) | `6f054bbb1836…` (`catalog.json`) |
| `/usr/lib/viewUnified4.so` | FTP + DNS UI | `acec670d203e…` (`catalog.json`) | `52486f978642…` (`catalog.json`) |

### Donor Firmware (For Phase 1 Offline Extraction Only)

- `Update_ILCE7M3V401.exe` — SHA-256 `ff33440ddf27d9eb6c5869789d396dce7401e8529d84b800c8fd8dd13ef6568f`
- `Update_ILCE7CV200.exe` — SHA-256 `801af0faed88ede1d46402297bf8e94b35ccb8fecd83d4b6b350c24cccaa5ce9`
- **Never** run these updaters against the ZV-1. Extract via `vendor/sony-zv1-ftp-unlock/scripts/en_1_extract_firmware.py` only after Phase 0 confirms stock 2.01 hashes.

## US-Specific Caveats (Track 2 — 5 GHz Wi-Fi)

- **Menu selector (`0x01070316`)**: China ZV-1 reads `0x54` → jump-table offset `0xcafB00`. Read `0x01070316` live in Phase 0 and resolve the exact `CmnViewSettingNodeWiFiSettingPage1::_getSubNode()` table entry offline before patching.
- **Calibration profiles (`0x00A5000B` AP / `0x00A5000C` STA)**: China uses `02` / `16` (`XR/76` / `XR/143`). In A7C templates (`dino2048/ZV-E10-5GHz-WiFi-Unlock/docs/regions.md`), North America (`88600 UC2`) uses `0x12` (18 → `XR/139`) and `0x19` (25 → `XR/146`) — untested on ZV-1 hardware; verify against onboard Wi-Fi calibration tables first.
- **WBI tradeoff**: Clearing `/dev/nflasha5`'s first 512 B (only if the Band menu stays hidden after cold boot) permanently slows cold boots after ~1 day idle or battery pull from ~0.5–1 s to ~3–5 s.

## Phases

1. **Phase 0 — Read-Only Probe & Dual-Pass Backup (Current)**
   - Run `scripts/phase0_probe_and_backup.sh` from SD card via `serviceshell` (zero writes to camera flash; no `status=none` in `dd`).
   - Record SHA-256 + permissions for all 5 target `.so` files, confirm 5 FTP donor paths are absent, dump 64 B around `viewUnified8.so` `0x352d8`.
   - Dual-pass backup `/dev/nflashaB0`, `/dev/nflashaB1`, `/dev/nflasha5` (strict match) and `/dev/nflasha` + copies of 5 stock `.so` files and `/setting/Backup.bin`.
   - Read 6 Backup attributes in `serviceshell`.
2. **Phase 1 — Offline Extraction, Derivation & Manifest Merge (Host Only)**
   - Download Sony donor updaters only after Phase 0 confirms stock 2.01 hashes.
   - Extract 5 donor libs via `vendor/sony-zv1-ftp-unlock/scripts/en_1_extract_firmware.py` and verify SHA-256s against `resources/catalog.json`.
   - Derive/verify 13-byte Min. SS patch for `viewUnified2.so` against exact target SHA-256 `47cea9e2…` (and `6f7c719f…` with FTP icon); skip Min. SS cleanly if it cannot be matched bit-for-bit.
   - Build unified `patch_manifest.json`, `rollback_manifest.json`, and in-place POSIX `1<>` point-writer.
3. **Phase 2 — SD-Card Dry Run**
   - Verify forward + rollback round-trip on SD copies before touching `/usr`.
4. **Phase 3 — Live Staged In-Place Patching (Track 1)**
   - `mount -o remount,rw /usr` → install 5 donors (`0555`, `fsync`, SHA-256) → in-place patch `viewUnified8.so` → `libObj.so` → `viewUnified4.so` → `viewUnified2.so` → `CautionConfig.so` → `sync` → restore `0555` → `remount,ro` → cold boot.
5. **Phase 4 — Hardware Verification**
   - Superior Auto (green/gold popup, JPEG multi-frame, RAW single-frame fallback), Min. SS (26 values, A-mode ISO AUTO shots), FTP (JPEG + ARW).
6. **Track 2 (Optional) — 5 GHz Wi-Fi**
   - Only after Track 1 is verified and US `0x01070316` + `UC2` profiles (`0x12`/`0x19`) are validated against the backup, with explicit confirmation before any WBI (`/dev/nflasha5`) clear.

## Phase 0 Instructions (Zero Writes to Flash)

1. Copy `scripts/phase0_probe_and_backup.sh` to the root of your ZV-1 SD card (≥ 8 GB free).
2. Prep camera: fully charged battery (or AC), `Power Save Start Time` = longest/off, `USB Connection` = `Auto`. Connect via USB to the Mac.
3. Launch `serviceshell`:
   ```sh
   /Users/jfan/Documents/GitHub/zv1-us-unlock-notes/scripts/open_serviceshell.sh
   ```
4. Read the 6 US Backup attributes (save the output):
   ```text
   bk r 0x01070316
   bk r 0x01071c54
   bk r 0x00a5000b
   bk r 0x00a5000c
   bk r 0x010708bf
   bk r 0x01070a5e
   ```
5. Run the probe & backup inside `serviceshell`:
   ```text
   shell
   sh /mnt/phase0_probe_and_backup.sh
   ```
6. Copy `/mnt/zv1bak/` off the SD card into `private/backups/`.
