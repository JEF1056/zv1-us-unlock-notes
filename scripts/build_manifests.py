#!/usr/bin/env python3
"""Build unified forward & rollback manifests for the US Sony ZV-1 (2.01) unlock stack.

Includes:
  - Superior Auto coexistence (viewUnified8.so, 1 site / 4 B)
  - ISO AUTO Min. SS (viewUnified2.so, 8 sites / 13 B)
  - FTP Transfer JPEG & RAW/ARW (5 donors + libObj/viewUnified4/viewUnified2/CautionConfig)
  - 5 GHz Wi-Fi (CautionConfig.so 0xcafb00 + 3 US UC2 Backup attributes)
  - 13 BIONZ X Creative Styles (CautionConfig.so 0xac82c8 + viewUnified2.so 0x865f8a)
  - Setup Audio Signals: OffShutter / OnlyShutter (CautionConfig.so 0xcb06ec)
  - Cam 1 Page 8/12: SpotMeteringLink, AelWShutter, ExposureStandard (viewUnified2.so)
  - Cam 2 Page 9/9: LCDQuality (viewUnified2.so, no WheelLock)
  - Cam 1 Page 2/12: RawFileType (viewUnified2.so, 3 -> 4 items)
  - Cam 1 Page 6/12: StillPrioritySetupAFS, StillPrioritySetupAFC (viewUnified2.so, 4 -> 6 items)
  - Cam 1 Page 10/12: AwbLockShutter, CustomExposureStep, AFFrameMoveAmt (viewUnified2.so, 1 -> 4 items)
  - Cam 2 Page 5/9: AntiFlickerShoot, ContShootRemain (viewUnified2.so, 3 -> 5 items)
  - Cont. Shoot. Length HUD gate: MDT_0091_07_CONTINUOUS_SHOOTING_REMAINING_DISPLAY (viewUnified2.so 0x5d8394)
  - Setup Page 6/6: CopyrightInformation, SavingAndReadingCameraSetting, WriteSerialNumber (viewUnified2.so, 1 -> 4 items)
  - NTSC/PAL startup warning silenced (viewUnified2.so, 2 sites / 6 B)
  - Two-way Uncompressed RAW <-> Cont. Shooting: Hi greyout (viewUnified2.so, 3 sites / 160 B; Mid & Lo left enabled)
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "vendor/sony-zv1-ftp-unlock/resources/catalog.json"
ORIG_LIBS_DIR = ROOT / "private/backups/zv1bak/orig_libs"
OUT_DIR = ROOT / "manifests"

MINSS_ONLY_SHA256 = "47cea9e2da31dfce7a2e0955f2dc8725df77f47f348829692f319659aea98d73"
MINSS_AND_FTP_ICON_SHA256 = "6f7c719f8d3828c690843c326b564fbd33f8c95e4f624421f59f61989c54b82f"
MINSS_PATCHES = [
    {"offset": "0x16b2b5", "old": "1303", "new": "9c06", "role": "Min. SS slot 1: ISOSensitivity"},
    {"offset": "0x16b46d", "old": "c802", "new": "0606", "role": "Min. SS slot 2: ISO_Auto_Min_Shutter_Speed_Menu"},
    {"offset": "0x16b6fd", "old": "d306", "new": "9903", "role": "Min. SS slot 3: NDFilter"},
    {"offset": "0x16c0ed", "old": "ee", "new": "e9", "role": "Min. SS slot 0: ExposureCompensation"},
    {"offset": "0x16c29d", "old": "5101", "new": "0b04", "role": "Min. SS slot 4: MeteringMode"},
    {"offset": "0x16c3e5", "old": "b9", "new": "63", "role": "Min. SS slot 5: FaceDetectionInMulti"},
    {"offset": "0x2f2fdc", "old": "58d8", "new": "607e", "role": "Min. SS literal pool ptr 0x00b90294 -> 0x00b8a89c"},
    {"offset": "0x2f2a2c", "old": "05", "new": "06", "role": "Min. SS ctor@0x2f2a2c count 5 -> 6 (write last)"},
]

SUPERIOR_AUTO_PATCHES = [
    {
        "offset": "0x352d8",
        "old": "fff7c9bf",
        "new": "01207047",
        "role": "Superior Auto coexistence",
    }
]

CREATIVE_STYLE_V2_PATCH = {
    "offset": "0x865f8a",
    "old": "71f551f9",
    "new": "032000bf",
    "role": "ViewCreativeStyle (0x865f8a): movs r0, #3; nop for 13 Creative Styles",
}

CONT_SHOOT_REMAIN_V2_PATCH = {
    "offset": "0x5d8394",
    "old": "044b054a",
    "new": "01207047",
    "role": "MDT_0091_07_CONTINUOUS_SHOOTING_REMAINING_DISPLAY (0x5d8394): movs r0, #1; bx lr",
}

NTSC_PAL_NAG_V2_PATCHES = [
    {
        "offset": "0x3ddb74",
        "old": "2de9f041",
        "new": "704700bf",
        "role": "ViewRootRemote/PowerSw (0x3ddb74): bx lr; nop to silence PAL/NTSC startup warning",
    },
    {
        "offset": "0x3debb4",
        "old": "f0b5",
        "new": "7047",
        "role": "ViewRootSelector (0x3debb4): bx lr to silence PAL/NTSC startup warning",
    },
]

# Two-way greyout in dead code cave after 0x3ddb74 (bx lr; nop):
#   - DriveMode::isValueGrayedOut(0x6add96): greys out Cont. Hi (r1==4) when RawFileType (0x70/0x2bb) == Uncompressed (1)
#   - RawFileType::isGrayedOut(0x6ecaf2): greys out RAW File Type when DriveMode (0x0c/0x166)==1 & ContSpeed (0x0c/0x168)==2 (Hi)
# Leaves Cont. Mid and Lo enabled. Cave must be written before hooks (and reverted after hooks on rollback).
RAW_UNCOMP_GUARD_V2_PATCHES = [
    {
        "offset": "0x3ddb78",
        "old": "82b0044600af90f88151002d59d107f108012e4801f8015da3f57eef07f1080101f8025d80462a48a3f576ef07f1080141f8085d394606462648a3f56eef0546fff7ceff022828d1b8f1000f39d1fb79012b0fd1002e34d1ba79012a31d1c5b93b68012b15d02368204640f69e01d3f8f0310de02bbbbb791bbb55b93b68012b07d02368204640f687610122d3f8f0319847012384f88131",
        "new": "70b588b004460d4668460021a7f5c8eca3f5e6e9a9f5ccee21466a460023a7f5fce8002638b168462946acf5edf910b1acf5e6f906466846a7f5e8e8304608b070bd04290cd107b5702040f2bb21fff7d7ff012802d10120bde80e80bde8074090b583b0d0f2ddb807b50c2040f26611fff7c6ff012809d10c2040f26811fff7bfff022802d10120bde80e80bde8074080b582b00ef373bf",
        "role": "Two-way Cont. Hi <-> Uncompressed RAW greyout helper/trampolines (cave 0x3ddb78, 152 B)",
    },
    {
        "offset": "0x6add96",
        "old": "90b583b0",
        "new": "2ff510bf",
        "role": "DriveMode::isValueGrayedOut (0x6add96): b.w 0x3ddbba (grey out Cont. Hi when Uncompressed RAW)",
    },
    {
        "offset": "0x6ecaf2",
        "old": "80b582b0",
        "new": "f1f475b8",
        "role": "RawFileType::isGrayedOut (0x6ecaf2): b.w 0x3ddbe0 (grey out RAW File Type when Cont. Hi)",
    },
]

V2_EXTRA_PAGES = [
    (
        "Cam 1 Page 8/12",
        0x2F2A50,
        0x2F2FE8,
        3,
        0x00B8AE94,
        [
            "FlashMode",
            "FlashComp",
            "CustomExpCompSet",
            "SpotMeteringLink",
            "AelWShutter",
            "ExposureStandard",
        ],
    ),
    (
        "Cam 2 Page 9/9",
        0x2F2C24,
        0x2F3084,
        2,
        0x00B8A868,
        [
            "SetupAudioSignals",
            "WriteDate",
            "LCDQuality",
        ],
    ),
    (
        "Setup Page 6/6",
        0x2F3204,
        0x2F3D14,
        1,
        0x00B8DC1C,
        [
            "Initialize",
            "CopyrightInformation",
            "SavingAndReadingCameraSetting",
            "WriteSerialNumber",
        ],
    ),
    (
        "Cam 1 Page 2/12",
        0x2F2978,
        0x2F2FA0,
        3,
        0x00B8D5C0,
        [
            "StillLongExposureNRforDM",
            "StillHighISONR",
            "StillColorSpace",
            "RawFileType",
        ],
    ),
    (
        "Cam 1 Page 6/12",
        0x2F2A08,
        0x2F2FD0,
        4,
        0x00B8A874,
        [
            "DispContAFArea",
            "PhaseDetectionAFArea",
            "AFAreaCycle",
            "SetFocus",
            "StillPrioritySetupAFS",
            "StillPrioritySetupAFC",
        ],
    ),
    (
        "Cam 1 Page 10/12",
        0x2F2A98,
        0x2F3000,
        1,
        0x00B8A88C,
        [
            "SoftSkin",
            "AwbLockShutter",
            "CustomExposureStep",
            "AFFrameMoveAmt",
        ],
    ),
    (
        "Cam 2 Page 5/9",
        0x2F2B94,
        0x2F3054,
        3,
        0x00B8D43C,
        [
            "CustomStillShutterType",
            "CustomReleaseWOCard",
            "StillSteadyShot",
            "AntiFlickerShoot",
            "ContShootRemain",
        ],
    ),
]

WIFI_5GHZ_CC_PATCH = {
    "offset": "0xcafb00",
    "old": "15",
    "new": "0b",
    "role": "5 GHz Wi-Fi jump table entry for 0x01070316=0x54",
}

CREATIVE_STYLE_CC_PATCH = {
    "offset": "0xac82c8",
    "old": "2e",
    "new": "33",
    "role": "CmnViewSettingNodeCreativeStyle::_getSubNode() (0xac8258): 7 -> 13 styles",
}

AUDIO_SIGNALS_CC_PATCH = {
    "offset": "0xcb06ec",
    "old": "3b",
    "new": "45",
    "role": "SetupAudioSignals: adds OffShutter / OnlyShutter",
}

BACKUP_ATTRIBUTES_FORWARD = [
    {
        "id": "0x00A5000B",
        "old": "0a",
        "new": "12",
        "role": "AP Wi-Fi calibration profile: XR/84 -> XR/139 (US 88600 UC2)",
    },
    {
        "id": "0x00A5000C",
        "old": "0a",
        "new": "19",
        "role": "STA Wi-Fi calibration profile: XR/84 -> XR/146 (US 88600 UC2)",
    },
    {
        "id": "0x01071C54",
        "old": "00",
        "new": "01",
        "role": "Wi-Fi Frequency Band menu switch",
    },
    {
        "id": "0x01070316",
        "expected": "54",
        "role": "Read-only menu selector check (do not modify)",
    },
    {
        "id": "0x00050304",
        "old": "00 00 00 00",
        "new": "32 9a 00 00",
        "role": "BKID_IMAGING_DATSZ_RAW_UNCOMPRESS: 0 -> 39474 KiB (2x compressed RAW 0x00050088=19737 KiB)",
    },
]

BACKUP_ATTRIBUTES_ROLLBACK = [
    {
        "id": "0x00A5000B",
        "old": "12",
        "new": "0a",
        "role": "Restore US stock AP Wi-Fi calibration profile (XR/84)",
    },
    {
        "id": "0x00A5000C",
        "old": "19",
        "new": "0a",
        "role": "Restore US stock STA Wi-Fi calibration profile (XR/84)",
    },
    {
        "id": "0x01071C54",
        "old": "01",
        "new": "00",
        "role": "Hide Wi-Fi Frequency Band menu switch",
    },
    {
        "id": "0x01070316",
        "expected": "54",
        "role": "Read-only menu selector check (do not modify)",
    },
    {
        "id": "0x00050304",
        "old": "32 9a 00 00",
        "new": "00 00 00 00",
        "role": "Restore stock BKID_IMAGING_DATSZ_RAW_UNCOMPRESS (0)",
    },
]

STOCK_SPECS = [
    (
        "viewUnified8.so",
        "16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128",
        "94d278be3a343fa825746cbfc2365ab62e658b17b7fb50bb6c2556460d53edf3",
    ),
    (
        "libObj.so",
        "49fd771830f5efc27d79ebef965eeadf68dad6fcae4b22710ed7b4af1350068d",
        "6f054bbb183667b462ad544aa16cd01436dbaf804b174f40d24c00cf87f86f11",
    ),
    (
        "viewUnified4.so",
        "acec670d203e7d847514493becc727714af65477e61897d224d0d4c394eaa4fb",
        "52486f978642050ca1d91ec31d622243afcd1b9d0c9ff929e878d29f4228d4be",
    ),
    (
        "viewUnified2.so",
        "6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e",
        None,  # verified dynamically against in-memory ELF build + printed
    ),
    (
        "CautionConfig.so",
        "5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a",
        "92a7151b1bda7043c0ffdf83b1a89aa2c71ff51d07525c13714c731e19bc50f2",
    ),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def bytes_to_octal_printf(data: bytes) -> str:
    return "".join(f"\\{b:03o}" for b in data)


def parse_elf_tables(data: bytes) -> tuple[dict[str, int], dict[int, tuple[int, int]]]:
    dynsym_off, dynsym_sz, dynstr_off = 0x4D68, 0x10020, 0x14D88
    sym_by_name: dict[str, int] = {}
    for idx in range(dynsym_sz // 16):
        st_name = struct.unpack_from("<I", data, dynsym_off + idx * 16)[0]
        end = data.find(b"\x00", dynstr_off + st_name)
        name = data[dynstr_off + st_name : end].decode("ascii", "replace")
        sym_by_name[name] = idx

    rel_by_vma: dict[int, tuple[int, int]] = {}
    for off in range(0x45CA8, 0x45CA8 + 0x1341D0, 8):
        r_offset, r_info = struct.unpack_from("<II", data, off)
        if (r_info & 0xFF) == 2:
            rel_by_vma[r_offset] = (off, r_info >> 8)
    return sym_by_name, rel_by_vma


def minimal_runs(
    before: bytes, after: bytes, label: str, mask_ranges: list[tuple[int, int]]
) -> list[dict]:
    changed = sorted(
        s + i
        for s, e in mask_ranges
        for i in range(e - s)
        if before[s + i] != after[s + i]
    )
    runs: list[list[int]] = []
    for pos in changed:
        if runs and pos == runs[-1][1]:
            runs[-1][1] = pos + 1
        else:
            runs.append([pos, pos + 1])
    return [
        {
            "offset": f"0x{s:x}",
            "old": before[s:e].hex(),
            "new": after[s:e].hex(),
            "role": label,
        }
        for s, e in runs
    ]


def build_page_patches(
    buf: bytearray,
    sym_by_name: dict[str, int],
    rel_by_vma: dict[int, tuple[int, int]],
    page_spec: tuple[str, int, int, int, int, list[str]],
) -> list[dict]:
    label, ctor_off, lit_off, old_cnt, base_vma, items = page_spec
    new_cnt = len(items)
    if buf[ctor_off] != old_cnt:
        raise ValueError(f"{label}: expected cnt={old_cnt} at 0x{ctor_off:x}, got {buf[ctor_off]}")

    before = bytes(buf)
    rel_ranges: list[tuple[int, int]] = []
    for k, short in enumerate(items):
        sym = sym_by_name["cmnViewSettingNodeRoot" + short]
        roff, _ = rel_by_vma[base_vma + 4 * k]
        struct.pack_into("<I", buf, roff + 4, (sym << 8) | 2)
        rel_ranges.append((roff + 4, roff + 8))

    new_lit = (base_vma - (ctor_off + 12 + 4)) & 0xFFFFFFFF
    struct.pack_into("<I", buf, lit_off, new_lit)
    buf[ctor_off] = new_cnt
    after = bytes(buf)

    # Emit .rel.dyn + literal pool diffs first, movs r2, #cnt byte LAST.
    patches = minimal_runs(before, after, f"{label}: reloc slot (0x{base_vma:x})", rel_ranges)
    patches += minimal_runs(before, after, f"{label}: lit ptr -> 0x{base_vma:x}", [(lit_off, lit_off + 4)])
    patches += [
        {
            "offset": f"0x{ctor_off:x}",
            "old": f"{old_cnt:02x}",
            "new": f"{new_cnt:02x}",
            "role": f"{label}: ctor count {old_cnt} -> {new_cnt} (write last)",
        }
    ]
    return patches


def check_non_overlapping(filename: str, patches: list[dict]) -> None:
    spans = []
    for p in patches:
        off = int(p["offset"], 16)
        old = bytes.fromhex(p["old"])
        new = bytes.fromhex(p["new"])
        if len(old) != len(new):
            raise ValueError(f"{filename} @ {p['offset']}: length mismatch")
        spans.append((off, off + len(old), p["offset"]))
    spans.sort()
    for (s1, e1, n1), (s2, e2, n2) in zip(spans, spans[1:]):
        if e1 > s2:
            raise ValueError(f"{filename}: overlapping patches {n1} and {n2}")


def apply_in_memory(data: bytes, patches: list[dict]) -> bytes:
    buf = bytearray(data)
    for p in patches:
        off = int(p["offset"], 16)
        old = bytes.fromhex(p["old"])
        new = bytes.fromhex(p["new"])
        got = bytes(buf[off : off + len(old)])
        if got != old:
            raise ValueError(
                f"precondition mismatch @ {p['offset']}: got {got.hex()} expected {old.hex()}"
            )
        buf[off : off + len(new)] = new
    return bytes(buf)


def write_tsv(path: Path, entries: list[dict]) -> None:
    lines = []
    for entry in entries:
        fn = entry["file"]
        lines.append(f"PRE\t{fn}\t{entry['pre_sha256']}")
        for p in entry["patches"]:
            off_dec = int(p["offset"], 16)
            new_b = bytes.fromhex(p["new"])
            old_hex = p["old"].lower()
            new_hex = p["new"].lower()
            lines.append(
                f"PATCH\t{fn}\t{off_dec}\t{len(new_b)}\t{old_hex}\t{new_hex}\t{bytes_to_octal_printf(new_b)}"
            )
        lines.append(f"POST\t{fn}\t{entry['post_sha256']}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    by_key = {
        (Path(v["target"]).name, v["original_sha256"]): v
        for v in catalog["variants"]
    }

    donors = [
        {
            "file": name,
            "bytes": meta["bytes"],
            "sha256": meta["sha256"],
            "mode": "0555",
        }
        for name, meta in catalog["libraries"].items()
    ]

    forward_entries = []
    rollback_entries = []

    for filename, stock_sha, target_sha in STOCK_SPECS:
        orig_path = ORIG_LIBS_DIR / filename
        orig_bytes = orig_path.read_bytes()
        if sha256_bytes(orig_bytes) != stock_sha:
            raise ValueError(f"{orig_path}: stock SHA-256 mismatch")

        if filename == "viewUnified8.so":
            patches = list(SUPERIOR_AUTO_PATCHES)
            variant_name = "superior_auto"
        elif filename == "viewUnified2.so":
            v = by_key[(filename, stock_sha)]
            ftp_patches = [
                {
                    "offset": p["offset"].lower(),
                    "old": p["old"].lower(),
                    "new": p["new"].lower(),
                    "role": p["role"],
                }
                for p in v["patches"]
            ]
            minss_only_sha = sha256_bytes(apply_in_memory(orig_bytes, MINSS_PATCHES))
            if minss_only_sha != MINSS_ONLY_SHA256:
                raise ValueError(f"viewUnified2.so: Min. SS-only SHA-256 {minss_only_sha} != {MINSS_ONLY_SHA256}")
            minss_ftp_sha = sha256_bytes(apply_in_memory(orig_bytes, ftp_patches + MINSS_PATCHES))
            if minss_ftp_sha != MINSS_AND_FTP_ICON_SHA256:
                raise ValueError(f"viewUnified2.so: Min. SS+FTP SHA-256 {minss_ftp_sha} != {MINSS_AND_FTP_ICON_SHA256}")

            sym_by_name, rel_by_vma = parse_elf_tables(orig_bytes)
            buf = bytearray(apply_in_memory(orig_bytes, ftp_patches + [CREATIVE_STYLE_V2_PATCH] + MINSS_PATCHES))
            extra_patches: list[dict] = []
            for spec in V2_EXTRA_PAGES:
                extra_patches.extend(build_page_patches(buf, sym_by_name, rel_by_vma, spec))

            patches = ftp_patches + [CREATIVE_STYLE_V2_PATCH, CONT_SHOOT_REMAIN_V2_PATCH] + MINSS_PATCHES + extra_patches + NTSC_PAL_NAG_V2_PATCHES + RAW_UNCOMP_GUARD_V2_PATCHES
            variant_name = "ftp_icon_minss_creative_style_qol_ntsc_pal_nag_antiflicker_tier1_raw_extra4_rawguard"
        elif filename == "CautionConfig.so":
            v = by_key[(filename, stock_sha)]
            ftp_patches = [
                {
                    "offset": p["offset"].lower(),
                    "old": p["old"].lower(),
                    "new": p["new"].lower(),
                    "role": p["role"],
                }
                for p in v["patches"]
            ]
            patches = ftp_patches + [WIFI_5GHZ_CC_PATCH, CREATIVE_STYLE_CC_PATCH, AUDIO_SIGNALS_CC_PATCH]
            variant_name = "ftp_menu_5ghz_creative_style_audio"
        else:
            v = by_key[(filename, stock_sha)]
            if v["candidate_sha256"] != target_sha:
                raise ValueError(f"{filename}: catalog target mismatch")
            patches = [
                {
                    "offset": p["offset"].lower(),
                    "old": p["old"].lower(),
                    "new": p["new"].lower(),
                    "role": p["role"],
                }
                for p in v["patches"]
            ]
            variant_name = v["name"]

        check_non_overlapping(filename, patches)

        fwd_bytes = apply_in_memory(orig_bytes, patches)
        fwd_sha = sha256_bytes(fwd_bytes)
        if target_sha is not None and fwd_sha != target_sha:
            raise ValueError(f"{filename}: forward SHA-256 {fwd_sha} != {target_sha}")

        rev_patches = [
            {
                "offset": p["offset"],
                "old": p["new"],
                "new": p["old"],
                "role": f"rollback: {p['role']}",
            }
            for p in reversed(patches)
        ]
        rb_bytes = apply_in_memory(fwd_bytes, rev_patches)
        rb_sha = sha256_bytes(rb_bytes)
        if rb_sha != stock_sha:
            raise ValueError(f"{filename}: rollback SHA-256 {rb_sha} != {stock_sha}")

        total_bytes = sum(len(bytes.fromhex(p["new"])) for p in patches)
        print(
            f"VERIFIED {filename} ({variant_name}): "
            f"{len(patches)} site(s), {total_bytes} B | "
            f"fwd={fwd_sha} rb={rb_sha[:12]}..."
        )

        forward_entries.append(
            {
                "file": filename,
                "target": f"/usr/lib/{filename}",
                "variant": variant_name,
                "pre_sha256": stock_sha,
                "post_sha256": fwd_sha,
                "patches": patches,
            }
        )
        rollback_entries.append(
            {
                "file": filename,
                "target": f"/usr/lib/{filename}",
                "variant": f"rollback_{variant_name}",
                "pre_sha256": fwd_sha,
                "post_sha256": stock_sha,
                "patches": rev_patches,
            }
        )

    rollback_entries.reverse()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    common = {
        "firmware": catalog["firmware"],
        "scope": "US Sony ZV-1 (2.01): Superior Auto + Min. SS + FTP + 5 GHz (UC2) + 13 Creative Styles + Audio Signals + Spot Metering Link/AEL w/ shutter/Exp Std Adjust + LCD Quality + Copyright Info + Save/Load Settings + Anti-Flicker Shoot + Priority Set AF-S/AF-C + Shutter AWB Lock + Exposure Step + RAW File Type (2-way Cont. Hi greyout; Mid/Lo enabled) + Write Serial Number + Cont. Shoot. Length + AF Frame Move Amt + NTSC/PAL startup warning silenced",
        "rollback_note": "Switch Creative Style back to Standard before running rollback.",
        "donors": donors,
    }
    (OUT_DIR / "unlock_forward.json").write_text(
        json.dumps(
            {
                **common,
                "direction": "forward",
                "backup_attributes": BACKUP_ATTRIBUTES_FORWARD,
                "files": forward_entries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (OUT_DIR / "unlock_rollback.json").write_text(
        json.dumps(
            {
                **common,
                "direction": "rollback",
                "backup_attributes": BACKUP_ATTRIBUTES_ROLLBACK,
                "files": rollback_entries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    write_tsv(OUT_DIR / "unlock_forward.tsv", forward_entries)
    write_tsv(OUT_DIR / "unlock_rollback.tsv", rollback_entries)
    print(f"Wrote unified manifests to {OUT_DIR}")


if __name__ == "__main__":
    main()
