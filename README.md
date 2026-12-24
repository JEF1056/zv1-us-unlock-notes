# US Sony ZV-1 (Firmware 2.01) Unlock Notes — macOS Workflow

Documentation and safety-first scripts for unlocking hidden features on a stock **US-model Sony ZV-1** running firmware **2.01** (`29114_04.2021031701`), executed from **macOS (Apple Silicon)**.

This repository contains **documentation and scripts only** — no Sony firmware, shared libraries, backups, or device-specific dumps are committed.

## Scope & Sequencing

- **Track 1 (First — No WBI Clear Needed, Cleanly Reversible):**
  1. **Superior Auto coexistence** (`viewUnified8.so`, 4 B at `0x352d8`)
  2. **ISO AUTO Min. SS** (`viewUnified2.so`, 13 B across 8 sites — offsets derived/verified offline against exact published SHA-256 `47cea9e2…`)
  3. **FTP transfer (JPEG & RAW/ARW)** (5 Sony donor `.so` libraries + in-place patches to `libObj.so`, `viewUnified4.so`, `viewUnified2.so`, and `CautionConfig.so`)
- **Track 2 (Deferred — Pending US Attribute Check & Rollback Safety):**
  4. **5 GHz Wi-Fi** (1 B jump-table edit in `CautionConfig.so` + 3 Backup attributes + conditional `/dev/nflasha5` WBI header clear; **do not** copy China `0xcafB00` / `02` / `16` values blindly — must resolve US `0x01070316` and verify `UC2` profiles `0x12`/`0x19` first)

## Current Status

- [x] Research upstream repos & verify file/offset overlap matrix
- [x] Set up macOS arm64 workspace, `.venv` (`libusb` + `Sony-PMCA-RE` + `sony-zv1-ftp-unlock`)
- [x] Prepare Phase 0 read-only probe & dual-pass backup script
- [ ] **Phase 0:** Run probe & dual-pass backup on US ZV-1, read 6 Backup attributes
- [ ] **Phase 1:** Download donor updaters, extract 5 donor libs, derive/verify Min. SS, build unified manifest
- [ ] **Phase 2:** SD-card dry run (forward + rollback round-trip)
- [ ] **Phase 3:** Live staged in-place writes on `/usr` (Track 1)
- [ ] **Phase 4:** On-camera verification (Superior Auto, Min. SS AE shots, FTP JPEG+ARW)
- [ ] **Track 2:** Evaluate 5 GHz Wi-Fi for US `UC2` & rollback safety

## Non-Negotiable Safety Rules

- **No verified BootROM/fastboot recovery** exists on the ZV-1. Always complete a dual-pass verified backup before any write.
- **In-place writes only** on live-mmapped `/usr/lib/*.so` files (unjournaled `ext2`, ~9.8 MiB free). Use POSIX `1<>` open-without-truncate; camera BusyBox `dd` has no `conv=notrunc`.
- **Never** pass `status=none` to camera BusyBox `dd`.
- **Never** run `ZAKE-Z`'s turnkey `en_2_unlock_ftp.py` / `en_4_restore.py` on a multi-modded camera (they enforce stock MD5/SHA-256 checks).
- **Never** flash a pre-unlock `a5.p1.img` backup back to `/dev/nflasha5` after adding donor `.so` files.
- **Never** commit `private/`, `firmware/`, `vendor/`, `*.img`, `*.bin`, `*.so`, or `*.exe`.

## Documentation & Scripts

- [docs/PLAN.md](docs/PLAN.md) — Full phased plan, reference SHA-256 table, and Phase 0 instructions
- [scripts/open_serviceshell.sh](scripts/open_serviceshell.sh) — macOS arm64 launcher for `pmca-console.py serviceshell`
- [scripts/phase0_probe_and_backup.sh](scripts/phase0_probe_and_backup.sh) — Read-only flash probe & dual-pass SD backup

## Quick Start (Phase 0)

See [docs/PLAN.md](docs/PLAN.md#phase-0-instructions-zero-writes-to-flash) for the exact step-by-step commands.

## Credits & Upstream References

- [Shangjin-Xiao/zv1-superior-auto-unlock-notes](https://github.com/Shangjin-Xiao/zv1-superior-auto-unlock-notes) — Superior Auto coexistence notes
- [Shangjin-Xiao/zv1-minss-ftp-unlock-notes](https://github.com/Shangjin-Xiao/zv1-minss-ftp-unlock-notes) — ISO AUTO Min. SS & FTP notes
- [Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes](https://github.com/Shangjin-Xiao/zv1-5ghz-wifi-unlock-notes) — 5 GHz Wi-Fi notes (CN ZV-1 2.01)
- [ZAKE-Z/sony-zv1-ftp-unlock](https://github.com/ZAKE-Z/sony-zv1-ftp-unlock) — FTP patch catalog & donor firmware extraction
- [dino2048/ZV-E10-5GHz-WiFi-Unlock](https://github.com/dino2048/ZV-E10-5GHz-WiFi-Unlock) — Region template reference (`docs/regions.md`)
- [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) — USB service shell
