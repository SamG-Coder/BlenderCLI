# Linux x64 and Apple Silicon

## Run a release

Choose your platform on the [release page](https://github.com/SamG-Coder/BlenderCLI/releases/latest). Download the matching `.tar.xz` and `SHA256SUMS.txt`. Compare the checksum for your file, then extract the whole archive. The examples below use v0.4.0.

### Linux x64

The release was built on Ubuntu 24.04. The bundled libraries require glibc 2.38 or newer. On a minimal Ubuntu 24.04 system the CPU path needs the following runtime packages, even without a display server.

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends libatomic1 libgl1 libsm6 libxext6 libopengl0 libxt6t64
sha256sum BlenderCLI-v0.4.0-linux-x64.tar.xz
tar -xf BlenderCLI-v0.4.0-linux-x64.tar.xz
cd BlenderCLI-v0.4.0-linux-x64
```

WSL2 selected CUDA on the tested RTX 5080. The WSL driver did not provide a usable OptiX runtime. Use `cycles auto` or `cycles cpu` there. A GPU render requires a compatible system driver.

### macOS on Apple Silicon

The package targets macOS 13 or newer. The [native release run](https://github.com/SamG-Coder/BlenderCLI/actions/runs/49074306162) used macOS 26. The app is ad hoc signed, without Developer ID signing or notarization. macOS may block launching downloaded code. Keep the app and launcher together. To put the command on your PATH, you can link to the launcher from another directory. For example, from the extracted directory, run `ln -s "$PWD/blender" "$HOME/.local/bin/blendercli"` if that directory already exists and is on PATH.

```sh
shasum -a 256 BlenderCLI-v0.4.0-macos-arm64.tar.xz
tar -xf BlenderCLI-v0.4.0-macos-arm64.tar.xz
cd BlenderCLI-v0.4.0-macos-arm64
codesign --verify --deep --strict BlenderCLI.app
```

The Metal drawing context supports headless EEVEE and Workbench rendering. The runner's paravirtual GPU stalled when running Cycles. Automatic mode skips those Metal devices and can use the CPU. Explicit `cycles metal` still requests Metal and may stall in such a VM. On a physical Apple M3 Max (40 GPU cores, macOS 27.3), a native build of `d24dec07` rendered the car preview with both `cycles metal` and `cycles auto`. Both reported Metal and produced 960 × 600 PNGs.

To check the GPU on a physical Mac, run the following from an extracted package. The first render may need to compile shaders. Check that the render reply reports `METAL` and names your GPU.

```sh
./blender run examples/car.py cycles metal preview out/metal.png
```

### Verify the command line

Run in the extracted folder. Use only trusted input. The assembly example writes an editable scene and the middle measurement should be about 6.7.

```sh
./blender shape help
./blender examples/assembly.py out/assembly
./blender open out/assembly/assembly.blend validate shape tape '{"name":"Sleeve","label":"middle"}'
./blender run examples/car.py validate cycles auto preview out/car.png
./blender --stream < examples/scene.jsonl
```

## Build from the current checkout

Use a native filesystem, including the Linux filesystem for WSL. Use a current C++ compiler, CMake, Ninja, Python 3 and Git LFS. On macOS the release used Xcode 26.6. On Ubuntu 24.04 the release used Clang 18, LLD 18 and the following development packages.

```sh
sudo apt-get install build-essential git git-lfs clang-18 lld-18 libomp-18-dev cmake ninja-build pkg-config \
  libgl-dev libegl-dev libx11-dev libxext-dev libxi-dev libxfixes-dev libxrandr-dev libxrender-dev \
  libxxf86vm-dev libxkbcommon-dev libasound2-dev libpulse-dev libjack-dev libfontconfig-dev \
  libfreetype-dev libdbus-1-dev xz-utils
export CC=clang-18 CXX=clang++-18
```

For a Git checkout, pass `--prepare` as the first argument to fetch the required data and pinned host libraries before building. Omit it for subsequent offline builds. To put the SDK, intermediate files, compiler temporary files and install on a separate drive, set an absolute work directory first.

```sh
export BLENDERCLI_WORK_DIR="/Volumes/MySSD/BlenderCLI"
bash cli/build-unix.sh --prepare
```

The work directory contains `lib-$platform`, `build-$platform` and `install-$platform` (for example, `install-macos_arm64`). Explicit `BLENDERCLI_LIBDIR`, `BLENDERCLI_BUILD_DIR` and `BLENDERCLI_INSTALL_DIR` take precedence. A mismatched external SDK stops preparation. Choose a fresh directory to keep the previous SDK available. Source assets still live in the checkout.

For manual preparation, fetch only the platform libraries for this host. Start in the checkout. The Git submodule pins choose the matching revisions. If you already have those libraries, point `BLENDERCLI_LIBDIR` at the prepared directory and skip the submodule commands.

```sh
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) platform=linux_x64 ;;
  Darwin-arm64) platform=macos_arm64 ;;
  *) echo "Unsupported host" >&2; exit 1 ;;
esac
git lfs pull --include='assets/**,release/**,scripts/**,doc/**' --exclude=''
GIT_LFS_SKIP_SMUDGE=1 git submodule update --init --checkout --depth 1 -- "lib/$platform"
git -C "lib/$platform" lfs pull
bash cli/build-unix.sh
```

The helper defaults to three build jobs. Set `CMAKE_BUILD_PARALLEL_LEVEL` to tune it. It writes to `out/build-$platform` and `out/install-$platform`. Override these with `BLENDERCLI_BUILD_DIR` and `BLENDERCLI_INSTALL_DIR`. Additional arguments go to CMake. Use a fresh build directory when changing compilers.

### Linux

The default profile uses CPU Cycles. To include the NVIDIA kernels, set `CUDA_HOME` to a CUDA toolkit and `OPTIX_ROOT_DIR` to the directory containing the OptiX SDK's `include` folder. The release used CUDA 13.3 and OptiX 9.1 headers. Adjust the kernel targets for your hardware.

```sh
export PATH="$CUDA_HOME/bin:$PATH"
bash cli/build-unix.sh -DWITH_LINKER_MOLD=OFF -DWITH_LINKER_LLD=ON \
  -DWITH_CYCLES_DEVICE_CUDA=ON -DWITH_CYCLES_CUDA_BINARIES=ON \
  -DCUDA_TOOLKIT_ROOT_DIR="$CUDA_HOME" '-DCYCLES_CUDA_BINARIES_ARCH=sm_75;sm_86;sm_120;compute_75' \
  -DWITH_CYCLES_CUDA_BUILD_SERIAL=OFF -DWITH_CYCLES_DEVICE_OPTIX=ON -DOPTIX_ROOT_DIR="$OPTIX_ROOT_DIR"
```

For either Linux profile, test the installed executable.

```sh
export BLENDERCLI_EXE="${BLENDERCLI_INSTALL_DIR:-${BLENDERCLI_WORK_DIR:-$PWD/out}/install-linux_x64}/blender"
python3 -m unittest discover -v -s checks -p 'test_*.py'
```

### Apple Silicon

The build enables Metal. On macOS the test suite defaults to the executable inside the unmodified build's `Blender.app` in the install directory. Set `BLENDERCLI_EXE` to test the staged launcher instead. The macOS runtime test checks the architecture and bundled Python paths with a clean environment. The bundled Python interpreter disables bytecode writes so imports preserve the package signature. The runtime test rechecks that signature after launching the staged app. The first Metal render can take several minutes to compile shaders.

Stage a fresh copy so the packaging script can rename the app, install the CLI icon and launcher, remove document associations and apply the ad hoc signature without changing your build tree. Supply a numeric version as the last argument.

```sh
stage=$(mktemp -d)
cp -R "${BLENDERCLI_INSTALL_DIR:-${BLENDERCLI_WORK_DIR:-$PWD/out}/install-macos_arm64}/Blender.app" "$stage/"
bash cli/package-macos.sh "$stage" cli/BlenderCLI.png 0.4.0
export BLENDERCLI_EXE="$stage/blender"
python3 -m unittest discover -v -s checks -p 'test_*.py'
```

These commands build a local runtime. A public package also needs notices, examples, corresponding source and checksums. The v0.4.0 [source ZIP](https://github.com/SamG-Coder/BlenderCLI/releases/download/v0.4.0/BlenderCLI-v0.4.0-source.zip) covers all three platforms. The Apple-specific changes are included. See the [release checks](README.md#release-checks) and [distribution notes](../DISTRIBUTION.md) for the native archive revisions and the refresh procedure.

### Optional macOS compatibility mode

To try the Python command layer without compiling, run these commands from the checkout with desktop Blender installed in Applications.

```sh
./cli/blender-app.sh help
./cli/blender-app.sh examples/panel.py out/compat/panel.blend
./cli/blender-app.sh open out/compat/panel.blend validate
./cli/blender-app.sh --stream < examples/scene.jsonl
```

Set `BLENDER_BIN` to the executable inside another Blender.app to select it. This launcher runs trusted scripts in background mode with factory settings. It requires the checkout's Python modules. The installed app supplies the file format, operators and render engines. Blender 5.0.1 lacks the quad sphere operator and uses the NumPy fallback for radial fields. The standalone `probe` command uses the app's Python library reader, so its results cover only the data blocks that reader exposes.

To test this mode, run `BLENDERCLI_EXE="$PWD/cli/blender-app.sh" python3 -m unittest discover -s checks -p 'test_*.py'`. Native-only tests require the fork.
