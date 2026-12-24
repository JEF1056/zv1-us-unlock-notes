#!/usr/bin/env python3
"""Build unified forward & rollback manifests for all 5 US Sony ZV-1 (2.01) unlocks.

Stacks:
  1. Superior Auto coexistence (viewUnified8.so, 1 site / 4 B)
  2. ISO AUTO Min. SS (viewUnified2.so, 8 sites / 13 B)
  3. FTP Transfer JPEG & RAW/ARW (5 donors + libObj/viewUnified4/viewUnified2/CautionConfig)
  4. 5 GHz Wi-Fi (CautionConfig.so 0xcafb00 + 3 US UC2 Backup attributes)
  5. 13 BIONZ X Creative Styles (CautionConfig.so 0xac82c8 + viewUnified2.so 0x865f8a)
"""

from __future__ import annotations

import hashlib
import json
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
        "5b99250d6b30cc09ee77acea7299daa0787b85786210d8d885e379281c29d84f",
    ),
    (
        "CautionConfig.so",
        "5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a",
        "3dd48305fdf77629b9b2d54f65cbb9b39dbf7cee1444c0ee3995e5e0886f90a1",
    ),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def bytes_to_octal_printf(data: bytes) -> str:
    return "".join(f"\\{b:03o}" for b in data)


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
            # Write FTP icon, Creative Style gate, and Min. SS reloc/ptr edits first;
            # Min. SS count byte (0x2f2a2c) goes last (and first on rollback).
            patches = ftp_patches + [CREATIVE_STYLE_V2_PATCH] + MINSS_PATCHES
            variant_name = "ftp_icon_minss_creative_style"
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
            patches = ftp_patches + [WIFI_5GHZ_CC_PATCH, CREATIVE_STYLE_CC_PATCH]
            variant_name = "ftp_menu_5ghz_creative_style"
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

        orig_path = ORIG_LIBS_DIR / filename
        orig_bytes = orig_path.read_bytes()
        if sha256_bytes(orig_bytes) != stock_sha:
            raise ValueError(f"{orig_path}: stock SHA-256 mismatch")

        if filename == "viewUnified2.so":
            minss_only_sha = sha256_bytes(apply_in_memory(orig_bytes, MINSS_PATCHES))
            if minss_only_sha != MINSS_ONLY_SHA256:
                raise ValueError(
                    f"viewUnified2.so: Min. SS-only SHA-256 {minss_only_sha} != {MINSS_ONLY_SHA256}"
                )
            minss_ftp_sha = sha256_bytes(
                apply_in_memory(orig_bytes, ftp_patches + MINSS_PATCHES)
            )
            if minss_ftp_sha != MINSS_AND_FTP_ICON_SHA256:
                raise ValueError(
                    f"viewUnified2.so: Min. SS+FTP SHA-256 {minss_ftp_sha} != {MINSS_AND_FTP_ICON_SHA256}"
                )

        fwd_bytes = apply_in_memory(orig_bytes, patches)
        fwd_sha = sha256_bytes(fwd_bytes)
        if fwd_sha != target_sha:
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
            f"fwd={fwd_sha[:12]}... rb={rb_sha[:12]}..."
        )

        forward_entries.append(
            {
                "file": filename,
                "target": f"/usr/lib/{filename}",
                "variant": variant_name,
                "pre_sha256": stock_sha,
                "post_sha256": target_sha,
                "patches": patches,
            }
        )
        rollback_entries.append(
            {
                "file": filename,
                "target": f"/usr/lib/{filename}",
                "variant": f"rollback_{variant_name}",
                "pre_sha256": target_sha,
                "post_sha256": stock_sha,
                "patches": rev_patches,
            }
        )

    rollback_entries.reverse()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    common = {
        "firmware": catalog["firmware"],
        "scope": "US Sony ZV-1 (2.01): Superior Auto + ISO AUTO Min. SS + FTP + 5 GHz Wi-Fi (UC2) + 13 Creative Styles",
        "rollback_note": "Switch Creative Style back to Standard in the camera menu before running rollback.",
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
