#!/usr/bin/env bash
# Build the private Linux library used only by autopad.py.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -sm) == 'Linux x86_64' ]] || exit 1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git clone --depth 1 --branch release-3.2.10 https://github.com/libsdl-org/SDL.git "$tmp/SDL"
cmake -S "$tmp/SDL" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release \
    -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF \
    -DSDL_JOYSTICK=ON -DSDL_HIDAPI=ON -DSDL_HIDAPI_JOYSTICK=ON \
    -DSDL_LIBUDEV=ON -DSDL_HIDAPI_LIBUSB=OFF -DSDL_UNIX_CONSOLE_BUILD=ON \
    -DSDL_AUDIO=OFF -DSDL_VIDEO=OFF -DSDL_RENDER=OFF -DSDL_GPU=OFF \
    -DSDL_CAMERA=OFF -DSDL_DIALOG=OFF -DSDL_TRAY=OFF
cmake --build "$tmp/build" --target SDL3-shared --parallel 2
lib="$tmp/build/libSDL3.so.0"
ldd "$lib"
python3 - "$lib" <<'PY'
import ctypes, sys
lib = ctypes.CDLL(sys.argv[1])
assert lib.SDL_GetVersion() == 3002010
assert b'SDL_JOYSTICK_HIDAPI_SWITCH' in open(sys.argv[1], 'rb').read()
PY
cp -L "$lib" assets/libSDL3.so.0
cp "$tmp/SDL/LICENSE.txt" assets/SDL3-LICENSE.txt
