#!/bin/sh
# Phase 0 read-only probe & dual-pass backup for Sony ZV-1 (firmware 2.01).
# Writes ONLY to /mnt/zv1bak/ on the SD card. Zero writes to camera flash.
set -eu

BAK="/mnt/zv1bak"
ORIG="$BAK/orig_libs"
REPORT="$BAK/phase0_report.txt"
HASHES="$BAK/backup_sha256.txt"

echo "=== Phase 0 Pre-flight ==="
if [ ! -d /mnt ]; then
  echo "ERROR: /mnt does not exist"
  exit 1
fi
busybox df -h /mnt || true
mkdir -p "$ORIG"

{
  echo "=== SYSTEM ==="
  uname -a || true
  echo "--- mount ---"
  mount || true
  echo "--- /proc/partitions ---"
  cat /proc/partitions || true
  echo "--- df /usr ---"
  busybox df -h /usr || true
  echo "--- df /mnt ---"
  busybox df -h /mnt || true

  echo ""
  echo "=== TARGET LIBRARIES (expected stock ZV-1 2.01) ==="
  for f in \
    /usr/lib/viewUnified8.so \
    /usr/lib/viewUnified2.so \
    /usr/lib/CautionConfig.so \
    /usr/lib/libObj.so \
    /usr/lib/viewUnified4.so
  do
    echo "--- $f ---"
    busybox ls -l "$f" 2>&1 || true
    busybox wc -c "$f" 2>&1 || true
    busybox sha256sum "$f" 2>&1 || true
  done

  echo ""
  echo "=== EXPECTED STOCK HASHES (reference) ==="
  echo "viewUnified8.so : 16d442c1d5eb1e27b4621d10cacbe8115c8e49f348e11073c5c3a502614b4128 (274480 B)"
  echo "viewUnified2.so : 6df626f5ea17970ddd48aeca52eeb924d119b22b8ed491ee643c907b033a840e"
  echo "CautionConfig.so: 5b0152c3c936a26b2638023916bc739e2ec54804240296fe8f16af36d22cd11a (16453532 B)"
  echo "libObj.so       : 49fd771830f5... (check full hash against catalog.json)"
  echo "viewUnified4.so : acec670d203e... (check full hash against catalog.json)"

  echo ""
  echo "=== FTP DONOR PATHS (should all be absent) ==="
  for f in \
    /usr/lib/libInfraFtpClient.so \
    /usr/lib/libInfraCertificate.so \
    /usr/lib/libcurl.so.4 \
    /usr/lib/libssh2.so.1 \
    /usr/lib/libnss_dns.so.2
  do
    busybox ls -l "$f" 2>&1 || true
  done

  echo ""
  echo "=== viewUnified8.so 64B AROUND 0x352d8 (0x352c0..0x352ff) ==="
  busybox dd if=/usr/lib/viewUnified8.so bs=1 skip=217792 count=64 2>/dev/null | busybox od -Ax -tx1 2>&1 || true

  echo ""
  echo "=== bk.elf CHECK ==="
  which bk.elf 2>&1 || true
  busybox ls -l /usr/bin/bk.elf 2>&1 || true
} > "$REPORT"

echo "Wrote $REPORT"

echo "=== Copying original libs and Backup.bin ==="
for f in \
  /usr/lib/viewUnified8.so \
  /usr/lib/viewUnified2.so \
  /usr/lib/CautionConfig.so \
  /usr/lib/libObj.so \
  /usr/lib/viewUnified4.so
do
  base="$(busybox basename "$f")"
  busybox cp "$f" "$ORIG/$base"
  src_h="$(busybox sha256sum "$f" | busybox awk '{print $1}')"
  dst_h="$(busybox sha256sum "$ORIG/$base" | busybox awk '{print $1}')"
  echo "$base src=$src_h dst=$dst_h"
  if [ "$src_h" != "$dst_h" ]; then
    echo "ERROR: hash mismatch copying $base"
    exit 1
  fi
done

if [ -f /setting/Backup.bin ]; then
  busybox cp /setting/Backup.bin "$ORIG/Backup.bin"
  echo "Copied /setting/Backup.bin"
fi

echo "=== Dual-pass partition backups (NO status=none) ==="
: > "$HASHES"

backup_pair() {
  dev="$1"
  name="$2"
  bs="$3"
  strict="$4"

  echo "Backing up $dev -> $name.p1.img (bs=$bs)..."
  busybox dd if="$dev" of="$BAK/$name.p1.img" bs="$bs"
  h1="$(busybox sha256sum "$BAK/$name.p1.img" | busybox awk '{print $1}')"
  echo "$name.p1.img  $h1" | tee -a "$HASHES"

  echo "Backing up $dev -> $name.p2.img (bs=$bs)..."
  busybox dd if="$dev" of="$BAK/$name.p2.img" bs="$bs"
  h2="$(busybox sha256sum "$BAK/$name.p2.img" | busybox awk '{print $1}')"
  echo "$name.p2.img  $h2" | tee -a "$HASHES"

  if [ "$strict" = "strict" ] && [ "$h1" != "$h2" ]; then
    echo "ERROR: dual-pass mismatch for $dev ($h1 vs $h2)"
    exit 1
  fi
}

backup_pair /dev/nflashaB0 b0 64k strict
backup_pair /dev/nflashaB1 b1 64k strict
backup_pair /dev/nflasha5  a5 64k strict
backup_pair /dev/nflasha   all 1M warn

echo "" >> "$HASHES"
echo "=== orig_libs sha256 ===" >> "$HASHES"
busybox sha256sum "$ORIG"/* >> "$HASHES" 2>&1 || true

sync
echo ""
echo "=== PHASE 0 COMPLETE ==="
echo "Next: exit shell back to pmca serviceshell and run these 6 read-only commands:"
echo "  bk r 0x01070316"
echo "  bk r 0x01071c54"
echo "  bk r 0x00a5000b"
echo "  bk r 0x00a5000c"
echo "  bk r 0x010708bf"
echo "  bk r 0x01070a5e"
echo "Then copy $BAK off the SD card into zv1-us-unlock-notes/private/backups/."
