@echo off
setlocal
cd /d "%~dp0.."
for /f "usebackq tokens=*" %%v in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSROOT=%%v"
if not defined VSROOT exit /b 1
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" || exit /b 1
set "PATH=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
if not defined BLENDERCLI_JOBS set "BLENDERCLI_JOBS=12"
if not defined BLENDERCLI_ARCH set "BLENDERCLI_ARCH=sm_120"
set "DEVICES=-DWITH_CYCLES_CUDA_BINARIES=OFF -DWITH_CYCLES_DEVICE_OPTIX=OFF -DWITH_CYCLES_DEVICE_CUDA=OFF"
if /I "%~1"=="nvidia" (
  if not exist "out\optix\include\optix.h" (
    echo Missing OptiX headers. Run cli\prepare.ps1 -Nvidia first.
    exit /b 2
  )
  set DEVICES=-DWITH_CYCLES_CUDA_BINARIES=ON -DCYCLES_CUDA_BINARIES_ARCH=%BLENDERCLI_ARCH% -DWITH_CYCLES_DEVICE_OPTIX=ON -DOPTIX_ROOT_DIR="%CD%\out\optix" -DWITH_CYCLES_DEVICE_CUDA=ON
) else if not "%~1"=="" (
  echo Usage: cli\build.cmd [nvidia]
  exit /b 2
)
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="%CD%\install" -DWITH_WINDOWS_RELEASE_PDB=OFF -DWITH_UNITY_BUILD=ON -DWITH_COMPILER_PRECOMPILED_HEADERS=ON %DEVICES% -DWITH_CODEC_FFMPEG=ON -DWITH_MOD_FLUID=ON -DWITH_USD=ON -DWITH_OPENVDB=ON -DWITH_IO_FBX=ON -DWITH_CYCLES_OSL=ON -DWITH_CYCLES_PATH_GUIDING=ON || exit /b 1
cmake --build build --target install --parallel %BLENDERCLI_JOBS%
