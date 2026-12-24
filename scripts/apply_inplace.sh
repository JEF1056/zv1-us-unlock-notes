#!/bin/sh
# Pure POSIX in-place patcher for ZV-1 BusyBox v1.29.3 and macOS sh.
# Uses POSIX 1<> open-without-truncate; never uses status=none, conv=notrunc,
# df, awk, od, which, tee, or tr.
set -eu

if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <target_dir> <manifest.tsv>" >&2
  exit 1
fi

TARGET_DIR="$1"
MANIFEST="$2"

if [ ! -d "$TARGET_DIR" ]; then
  echo "ERROR: target dir does not exist: $TARGET_DIR" >&2
  exit 1
fi
if [ ! -f "$MANIFEST" ]; then
  echo "ERROR: manifest does not exist: $MANIFEST" >&2
  exit 1
fi

HAS_BB=0
if [ -x /bin/busybox ]; then
  HAS_BB=1
  DD="/bin/busybox dd"
  XXD="/bin/busybox xxd"
  SHA_CMD="/bin/busybox sha256sum"
  FSYNC_CMD="/bin/busybox fsync"
  SYNC_CMD="/bin/busybox sync"
else
  DD="dd"
  XXD="xxd"
  SHA_CMD="shasum -a 256"
  FSYNC_CMD=""
  SYNC_CMD=""
fi

sha256_of() {
  # shellcheck disable=SC2046
  set -- $($SHA_CMD "$1")
  echo "$1"
}

read_hex() {
  out=""
  for chunk in $($DD if="$1" bs=1 skip="$2" count="$3" 2>/dev/null | $XXD -p); do
    out="${out}${chunk}"
  done
  echo "$out"
}

TAB="$(printf '\t')"

# Pre-flight: verify every PRE hash before writing a single byte.
while IFS="$TAB" read -r kind file a _rest; do
  case "$kind" in
    PRE)
      path="$TARGET_DIR/$file"
      [ -f "$path" ] || { echo "ERROR: missing $path" >&2; exit 1; }
      got="$(sha256_of "$path")"
      if [ "$got" != "$a" ]; then
        echo "ERROR: PRE hash mismatch on $file: got $got expected $a" >&2
        exit 1
      fi
      ;;
  esac
done < "$MANIFEST"

COUNT_PATCH=0
COUNT_POST=0

while IFS="$TAB" read -r kind file a b c d e; do
  case "$kind" in
    ""|"#"*) continue ;;
    PRE)
      path="$TARGET_DIR/$file"
      [ -f "$path" ] || { echo "ERROR: missing $path" >&2; exit 1; }
      got="$(sha256_of "$path")"
      if [ "$got" != "$a" ]; then
        echo "ERROR: PRE hash mismatch on $file: got $got expected $a" >&2
        exit 1
      fi
      ;;
    PATCH)
      path="$TARGET_DIR/$file"
      off="$a"
      len="$b"
      old_hex="$c"
      new_hex="$d"
      new_octal="$e"
      got="$(read_hex "$path" "$off" "$len")"
      if [ "$got" != "$old_hex" ]; then
        echo "ERROR: old bytes mismatch on $file @$off: got $got expected $old_hex" >&2
        exit 1
      fi
      # In-place write without truncation via POSIX 1<>
      printf "$new_octal" | $DD bs=1 seek="$off" count="$len" 1<> "$path" 2>/dev/null
      after="$(read_hex "$path" "$off" "$len")"
      if [ "$after" != "$new_hex" ]; then
        echo "ERROR: post-write verify failed on $file @$off: got $after expected $new_hex" >&2
        exit 1
      fi
      COUNT_PATCH=$((COUNT_PATCH + 1))
      ;;
    POST)
      path="$TARGET_DIR/$file"
      if [ "$HAS_BB" -eq 1 ]; then
        $FSYNC_CMD "$path"
      fi
      got="$(sha256_of "$path")"
      if [ "$got" != "$a" ]; then
        echo "ERROR: POST hash mismatch on $file: got $got expected $a" >&2
        exit 1
      fi
      echo "PASS $file $got"
      COUNT_POST=$((COUNT_POST + 1))
      ;;
    *)
      echo "ERROR: unknown manifest record kind: $kind" >&2
      exit 1
      ;;
  esac
done < "$MANIFEST"

if [ "$HAS_BB" -eq 1 ]; then
  $SYNC_CMD
fi

echo "ALL PASS ($COUNT_POST file(s), $COUNT_PATCH patch site(s))"
