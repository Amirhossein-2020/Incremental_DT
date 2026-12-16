#!/bin/sh
# Builds the programs used by the experiments into experiments/bin/.
# Run from anywhere:  sh experiments/build.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(dirname "$HERE")"
ORIG="$REPO/original/gemsiv/delaunay"
BIN="$HERE/bin"
BUILD="$HERE/build"
CXX="${CXX:-g++} -std=c++17 -w"
mkdir -p "$BIN" "$BUILD/double"

# 1) The ORIGINAL code, byte-for-byte as in the Graphics Gems repository,
#    linked with a small driver that records the edges Subdivision::Draw() emits.
$CXX -O0 -fno-strict-aliasing -I "$ORIG" -x c++ "$ORIG/quadedge.C" -x none \
    "$HERE/drivers/orig_driver.cpp" -o "$BIN/orig_driver"

# 2) The instrumented copy (float, as in the repository). The hooks marked [TRACE]
#    only read the data structure and count events; the algorithm is unchanged.
#    quadedge.C includes "../../fakeirisgl.h": with -iquote $ORIG that resolves to
#    original/fakeirisgl.h, while "quadedge.h" is found first in the file's own folder.
$CXX -O2 -iquote "$HERE/instrumented" -iquote "$ORIG" \
    -x c++ "$HERE/instrumented/quadedge.C" "$HERE/instrumented/tracer.C" \
    "$HERE/drivers/trace_driver.cpp" -o "$BIN/trace_driver"

# 3) The same instrumented copy with `typedef double Real;` (the 1994 original used double).
cp "$HERE/instrumented/"*.h "$HERE/instrumented/"*.C "$BUILD/double/"
sed -i 's/^typedef float Real;/typedef double Real;/' "$BUILD/double/geom2d.h"
grep -q '^typedef double Real;' "$BUILD/double/geom2d.h"
$CXX -O2 -iquote "$BUILD/double" -iquote "$ORIG" \
    -x c++ "$BUILD/double/quadedge.C" "$BUILD/double/tracer.C" \
    "$HERE/drivers/trace_driver.cpp" -o "$BIN/trace_driver_double"
echo "built: $(ls "$BIN" | tr '\n' ' ')"
