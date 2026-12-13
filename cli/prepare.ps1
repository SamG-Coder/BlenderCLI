# SPDX-License-Identifier: GPL-2.0-or-later
# Fetch only the data needed by Windows x64 Release.
[CmdletBinding()]
param([switch]$Nvidia, [switch]$FullSdk)
$ErrorActionPreference = 'Stop'
function Invoke-CheckedGit {
    & git @args
    if ($LASTEXITCODE) { throw "Git failed ($LASTEXITCODE) $args" }
}
Push-Location (Split-Path $PSScriptRoot)
$previous = $env:GIT_LFS_SKIP_SMUDGE
try {
    Remove-Item Env:GIT_LFS_SKIP_SMUDGE -ErrorAction SilentlyContinue
    $lib = 'lib/windows_x64'
    $pin = '877c39f494ea17402a1d9ce8cc078bddb754cc74'
    if (Test-Path .git) {
        Invoke-CheckedGit lfs pull '--include=assets/**,release/**,scripts/**,doc/**' '--exclude='
        $env:GIT_LFS_SKIP_SMUDGE = '1'
        Invoke-CheckedGit submodule update --init --checkout --depth 1 $lib
    } elseif (!(Test-Path "$lib/.git")) {
        $env:GIT_LFS_SKIP_SMUDGE = '1'
        Invoke-CheckedGit clone --no-checkout --depth 1 https://projects.blender.org/blender/lib-windows_x64.git $lib
        Invoke-CheckedGit -C $lib fetch --depth 1 origin $pin
        Invoke-CheckedGit -C $lib checkout --detach $pin
    }
    if ((git -C $lib rev-parse HEAD) -ne $pin) { throw "Wrong Windows libraries checkout. Expected $pin" }
    Remove-Item Env:GIT_LFS_SKIP_SMUDGE -ErrorAction SilentlyContinue
    $exclude = @('**/*.pdb','**/*_d.lib','**/*_d.dll','**/*_debug.lib','**/*_debug.dll','llvm/**/Debug/**')
    if (!$FullSdk) {
        # Both Release profiles use Eigen headers and the SYCL runtime. Keep the
        # SYCL libraries and DLLs for Embree and the Intel denoiser.
        $exclude += @('llvm/lib/*.lib','dpcpp/bin/*.exe','eigen/lib/*_static.lib',
                      'ceres/bin/ceres-debug.dll','ceres/lib/ceres-debug.lib')
    }
    Invoke-CheckedGit -C $lib lfs pull ("--exclude=" + ($exclude -join ','))
    if ($Nvidia) {
        if (!(Test-Path out/optix)) {
            Invoke-CheckedGit clone --depth 1 --branch v9.1.0 https://github.com/NVIDIA/optix-dev.git out/optix
        }
        if ((git -C out/optix rev-parse HEAD) -ne 'f1f6dd803f3159992d248178f6e09421c6eb8b6d') { throw 'Expected NVIDIA OptiX headers v9.1.0' }
    }
} finally {
    $env:GIT_LFS_SKIP_SMUDGE = $previous
    Pop-Location
}
