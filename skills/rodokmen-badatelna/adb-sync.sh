#!/usr/bin/env bash
# Requirements and phone setup are in usage() below; print them with -h.
set -u -o pipefail

usage() {
  cat <<'EOF'
Usage: adb-sync.sh [-s SOURCE] [-i SECONDS] [TARGET]

Copy every file added to a folder on an Android device into a local folder.
Only files added after the start are copied. Files already there are ignored.
Hidden files and folders (names starting with a dot) are skipped.

Options (an option beats its environment variable, which beats the default):
  -s SOURCE   folder on the device, subfolders included
              env ADB_SYNC_SOURCE, default /sdcard/DCIM/Camera
  -i SECONDS  how often to check for new files
              env ADB_SYNC_INTERVAL, default 5 
  TARGET      local folder to copy into
              env ADB_SYNC_TARGET, required
  -h          show this help

Laptop needs:
  - adb with USB permission rules
    Debian/Ubuntu: sudo apt install adb (pulls in android-sdk-platform-tools-common)
    Fedora: sudo dnf install android-tools; Arch: sudo pacman -S android-tools android-udev
  - bash 4 or newer, and numfmt (GNU coreutils)

One-time phone setup:
  1. Settings > About phone: tap "Build number" 7 times.
  2. Settings > Developer options: turn on "USB debugging".
  3. Connect the USB cable. On the phone tap "Allow" and tick
     "Always allow from this computer".
  Check: "adb devices" must list the phone with state "device".

More than one device: export ANDROID_SERIAL=<serial from "adb devices">
Stop with Ctrl+C.

Examples:
  adb-sync.sh ~/Pictures/phone
  adb-sync.sh -i 5 -s /sdcard/DCIM ~/Pictures/phone
  ADB_SYNC_INTERVAL=30 ADB_SYNC_TARGET=~/Pictures/phone adb-sync.sh
EOF
}

source="${ADB_SYNC_SOURCE:-/sdcard/DCIM/Camera}"
interval="${ADB_SYNC_INTERVAL:-5}"
while getopts ':s:i:h' opt; do
  case "$opt" in
    s) source="$OPTARG" ;;
    i) interval="$OPTARG" ;;
    h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
target="${1:-${ADB_SYNC_TARGET:-}}"
source="${source%/}"

[ -n "$target" ] || { echo "error: no TARGET folder given (see -h)" >&2; exit 2; }
[[ "$interval" =~ ^[1-9][0-9]*$ ]] || { echo "error: interval must be a whole number of seconds > 0" >&2; exit 2; }
command -v adb >/dev/null || { echo "error: adb not found, install Android platform-tools" >&2; exit 1; }

q() { printf "'%s'" "${1//\'/\'\\\'\'}"; }
rsh() { adb shell "$1" </dev/null 2>/dev/null | tr -d '\r'; }

echo "Connecting to the device..."
state="$(adb get-state 2>&1)"
if [ "$state" != device ]; then
  echo "error: no ready device: $state" >&2
  echo "Run '$0 -h' for the phone setup steps." >&2
  exit 1
fi
rsh "test -d $(q "$source")" || { echo "error: folder $source does not exist on the device" >&2; exit 1; }
mkdir -p "$target" || exit 1
target="$(cd "$target" && pwd)"

# the marker's mtime is the start time; find -newer then returns only files added since, however big the folder
marker="/data/local/tmp/adb-sync.$$"
arm() { rsh "touch $(q "$marker")"; }
cleanup() { rsh "rm -f $(q "$marker")"; echo; echo "Stopped."; exit 0; }
list() { rsh "find $(q "$source") -mindepth 1 -name '.*' -prune -o -type f -newer $(q "$marker") -exec stat -c '%s %n' {} +"; }

arm || { echo "error: cannot write the start marker on the device" >&2; exit 1; }
trap cleanup INT TERM

echo "Device: $(rsh 'getprop ro.product.model'), watching $source -> $target"
echo "Ready to sync, checking every ${interval} seconds... (Ctrl+C to stop)"

declare -A pending=() copied=()
offline=0
while sleep "$interval"; do
  if ! out="$(list)"; then
    if [ "$(adb get-state 2>/dev/null)" != device ]; then
      [ "$offline" = 1 ] || echo "Device disconnected, waiting for it..."
      offline=1
    elif ! rsh "test -f $(q "$marker")"; then
      arm && echo "Device restarted, watching for files added from now on."
    fi
    continue
  fi
  [ "$offline" = 0 ] || { echo "Device back, watching again."; offline=0; }

  while IFS=' ' read -r size path; do
    [ -n "$path" ] || continue
    [ -z "${copied[$path]:-}" ] || continue
    rel="${path#"$source"/}"
    if [ "$size" = 0 ] || [ "${pending[$path]:-}" != "$size" ]; then
      [ -n "${pending[$path]:-}" ] || echo "New file: $rel (waiting until it is fully written)"
      pending[$path]="$size"
      continue
    fi
    dest="$target/$rel"
    mkdir -p "$(dirname "$dest")"
    if adb pull "$path" "$dest" </dev/null >/dev/null 2>&1; then
      copied[$path]=1
      unset 'pending[$path]'
      echo "$(date +%H:%M:%S) synced $rel -> $dest ($(numfmt --to=iec "$size"))"
    else
      echo "Failed to copy $rel, will retry." >&2
    fi
  done <<<"$out"
done
