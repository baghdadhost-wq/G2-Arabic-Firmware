#!/usr/bin/env bash
set -euo pipefail
p=qualification/android-raster
mkdir -p "$p/report"
adb install -r "$p/build/outputs/apk/debug/android-raster-debug.apk" || {
  apk=$(find "$p/build/outputs/apk/debug" -name '*.apk' -print -quit)
  test -n "$apk"; adb install -r "$apk"
}
adb shell am instrument -w com.faceclaw.arabic.diagnostic/.ArabicRasterTest | tee "$p/report/instrumentation.txt"
grep -q 'ARABIC_NATIVE_RASTER_VERIFIED samples=15' "$p/report/instrumentation.txt"
grep -q 'INSTRUMENTATION_CODE: -1' "$p/report/instrumentation.txt"
for size in 12 16 24; do
  for index in 0 1 2 3 4; do
    name="raster-$size-$index.pgm"
    adb exec-out run-as com.faceclaw.arabic.diagnostic cat "files/$name" > "$p/report/$name"
    test -s "$p/report/$name"
  done
done
