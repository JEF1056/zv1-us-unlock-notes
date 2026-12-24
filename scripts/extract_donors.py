#!/usr/bin/env python3
"""Extract and SHA-256 verify the 5 FTP donor libraries into private/donors/.

Matches donor EXEs by filename in firmware/ so Sony's re-wrapped a7C installer
works while still strictly verifying internal model ID, firmware version,
source_sha256, patch plan preconditions, and final_sha256.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR_FTP = ROOT / "vendor/sony-zv1-ftp-unlock"
FIRMWARE_DIR = ROOT / "firmware"
OUT_DIR = ROOT / "private/donors"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    sys.path.insert(0, str(VENDOR_FTP / "scripts/vendor"))
    sys.path.insert(0, str(VENDOR_FTP / "scripts"))
    import extract_firmware as ef

    manifest = json.loads(
        (VENDOR_FTP / "resources/firmware_sources.json").read_text(encoding="utf-8")
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generated: dict[str, bytes] = {}
    for key, spec in manifest["firmware"].items():
        exe_path = FIRMWARE_DIR / spec["filename"]
        if not exe_path.is_file():
            raise FileNotFoundError(f"Missing firmware EXE: {exe_path}")
        wanted = {
            name: row
            for name, row in manifest["libraries"].items()
            if row["firmware"] == key
        }
        extracted = ef.extract_libraries(exe_path, spec, wanted)
        for name, data in extracted.items():
            row = wanted[name]
            if "patch_plan" in row:
                plan = json.loads(
                    (VENDOR_FTP / row["patch_plan"]).read_text(encoding="utf-8")
                )
                data = ef.apply_patches(data, plan)
            got = sha256_bytes(data)
            if got != row["final_sha256"]:
                raise ValueError(
                    f"{name}: final SHA-256 {got} != {row['final_sha256']}"
                )
            generated[name] = data

    # Write only after every donor passes hash verification.
    for name, data in generated.items():
        dest = OUT_DIR / name
        fd, tmp = tempfile.mkstemp(prefix=".donor-", dir=OUT_DIR)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
        finally:
            if Path(tmp).exists():
                Path(tmp).unlink()
        print(f"VERIFIED {name} {sha256_bytes(data)} ({len(data)} B)")


if __name__ == "__main__":
    main()
