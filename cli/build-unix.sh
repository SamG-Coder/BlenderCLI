#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Build an already prepared checkout. Additional arguments go to CMake.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)
    platform=linux_x64
    options=(
      -DWITH_LIBS_PRECOMPILED=ON -DWITH_INSTALL_PORTABLE=ON -DWITH_CPU_CHECK=ON
      -DWITH_JACK_DYNLOAD=ON -DWITH_PULSEAUDIO_DYNLOAD=ON
      -DWITH_CYCLES_DEVICE_CUDA=OFF -DWITH_CYCLES_CUDA_BINARIES=OFF
      -DWITH_CYCLES_DEVICE_OPTIX=OFF -DWITH_CYCLES_NATIVE_ONLY=OFF
    )
    ;;
  Darwin-arm64)
    platform=macos_arm64
    options=(-DCMAKE_OSX_ARCHITECTURES=arm64 -DWITH_CYCLES_DEVICE_METAL=ON)
    ;;
  *)
    echo "This build helper supports Linux x64 and Apple Silicon macOS." >&2
    exit 1
    ;;
esac

work=${BLENDERCLI_WORK_DIR:-"$root/out"}
build=${BLENDERCLI_BUILD_DIR:-"$work/build-$platform"}
prefix=${BLENDERCLI_INSTALL_DIR:-"$work/install-$platform"}
if [[ -n ${BLENDERCLI_WORK_DIR:-} ]]; then
  mkdir -p "$work/tmp"
  TMPDIR=$(cd "$work/tmp" && pwd -P)
  export TMPDIR
  lib=${BLENDERCLI_LIBDIR:-"$work/lib-$platform"}
else
  lib=${BLENDERCLI_LIBDIR:-"$root/lib/$platform"}
fi

if [[ ${1:-} == --prepare ]]; then
  shift
  unset GIT_LFS_SKIP_SMUDGE
  pin=$(git -C "$root" rev-parse "HEAD:lib/$platform")
  git -C "$root" lfs pull --include='assets/**,release/**,scripts/**,doc/**' --exclude=''
  if [[ "$lib" == "$root/lib/$platform" ]]; then
    GIT_LFS_SKIP_SMUDGE=1 git -C "$root" submodule update --init --checkout --depth 1 -- "lib/$platform"
  elif [[ ! -e "$lib/.git" ]]; then
    url=$(git config -f "$root/.gitmodules" --get "submodule.lib/$platform.url")
    GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout --depth 1 "$url" "$lib"
    if ! git -C "$lib" cat-file -e "$pin^{commit}" 2>/dev/null; then
      git -C "$lib" fetch --depth 1 origin "$pin"
    fi
    GIT_LFS_SKIP_SMUDGE=1 git -C "$lib" checkout --detach "$pin"
  fi
  if [[ $(git -C "$lib" rev-parse HEAD) != "$pin" ]]; then
    echo "Expected SDK $pin in $lib. Choose a fresh BLENDERCLI_LIBDIR." >&2
    exit 1
  fi
  git -C "$lib" lfs pull
fi
if [[ ! -d "$lib/python" ]]; then
  echo "Missing $platform libraries under $lib. See cli/PLATFORMS.md." >&2
  exit 1
fi
cmake -S "$root" -B "$build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DLIBDIR="$lib" \
  -DCMAKE_C_FLAGS_RELEASE="-O2 -DNDEBUG" -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG" \
  -DWITH_UNITY_BUILD=ON -DWITH_COMPILER_PRECOMPILED_HEADERS=ON \
  -DWITH_PYTHON_INSTALL=ON -DWITH_CYCLES_OSL=ON -DWITH_CYCLES_PATH_GUIDING=ON \
  -DWITH_CODEC_FFMPEG=ON -DWITH_MOD_FLUID=ON -DWITH_USD=ON -DWITH_OPENVDB=ON \
  -DWITH_IO_FBX=ON "${options[@]}" "$@"
cmake --build "$build" --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-3}" --target install
