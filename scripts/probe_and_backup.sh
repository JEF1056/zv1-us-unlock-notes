#!/bin/sh
# Read-only probe & dual-pass backup for Sony ZV-1 (firmware 2.01).
# Writes ONLY to /mnt/zv1bak/ on the SD card. Zero writes to camera flash.
set -eu

BAK="/mnt/zv1bak"
ORIG="$BAK/orig_libs"
REPORT="$BAK/probe_report.txt"
HASHES="$BAK/backup_sha256.txt"

echo "=== Pre-flight ==="
if ! busybox grep -q ' /mnt ' /proc/mounts; then
  echo "ERROR: /mnt is not mounted"
  exit 1
fi
mkdir -p "$ORIG"

sha256_of() {
  set -- $(busybox sha256sum "$1")
  echo "$1"
}

{
  echo "=== SYSTEM ==="
  uname -a || true
  echo "--- mount ---"
  mount || true
  echo "--- /proc/partitions ---"
  cat /proc/partitions || true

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
  echo "libObj.so       : 49fd771830f5efc27d79ebef965eeadf68dad6fcae4b22710ed7b4af1350068d (21337808 B)"
  echo "viewUnified4.so : acec670d203e7d847514493becc727714af65477e61897d224d0d4c394eaa4fb (3200544 B)"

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
  busybox dd if=/usr/lib/viewUnified8.so bs=1 skip=217792 count=64 2>/dev/null | busybox xxd 2>&1 || true

  echo ""
  echo "=== bk.elf CHECK ==="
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
  src_h="$(sha256_of "$f")"
  dst_h="$(sha256_of "$ORIG/$base")"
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
  h1="$(sha256_of "$BAK/$name.p1.img")"
  echo "$name.p1.img  $h1"
  echo "$name.p1.img  $h1" >> "$HASHES"

  echo "Backing up $dev -> $name.p2.img (bs=$bs)..."
  busybox dd if="$dev" of="$BAK/$name.p2.img" bs="$bs"
  h2="$(sha256_of "$BAK/$name.p2.img")"
  echo "$name.p2.img  $h2"
  echo "$name.p2.img  $h2" >> "$HASHES"

  if [ "$strict" = "strict" ] && [ "$h1" != "$h2" ]; then
    echo "ERROR: dual-pass mismatch for $dev ($h1 vs $h2)"
    exit 1
  elif [ "$h1" != "$h2" ]; then
    echo "WARNING: dual-pass mismatch for $dev ($h1 vs $h2)"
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
echo "=== BACKUP COMPLETE ==="
echo "Next: exit shell back to pmca serviceshell and run these 6 read-only commands:"
echo "  bk r 0x01070316"
echo "  bk r 0x01071c54"
echo "  bk r 0x00a5000b"
echo "  bk r 0x00a5000c"
echo "  bk r 0x010708bf"
echo "  bk r 0x01070a5e"
echo "Then copy $BAK off the SD card into zv1-us-unlock-notes/private/backups/."
