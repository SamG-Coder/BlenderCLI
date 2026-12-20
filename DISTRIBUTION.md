# BlenderCLI distribution notes

BlenderCLI is an independent modified distribution of Blender. Blender Foundation and the original authors retain their copyrights. See [AUTHORS](AUTHORS). This fork is provided without warranty under the [GNU General Public License version 3](LICENSE). There is no endorsement by the Blender Foundation.

## Changes and provenance

- **21 December 2026** — v0.5.0 adds native triangle self-intersection checks, persistent OptiX animation refits, temporary render batches and a subdivision memory estimate. Windows x64 is built from the tagged sources with CUDA sm_120 and OptiX. See [animation notes](cli/ANIMATION.md).

- **14 December 2026** — v0.4.0 updates the command layer, agent guide, modelling examples and tests. Changes include subdivision preflight, calibrated multi-view fitting, panel construction, surface detail, fibres and sampled assembly motion. The native executables come from the verified v0.3.0 archives. The Mac app is re-signed after the update. The GLB viewer and its model live in a separate project.

- **13 December 2026** — added Linux x64 and Apple Silicon packages. The Mac build connects the offscreen Metal context, reports initialization failures on stderr, and skips paravirtual Metal devices during automatic Cycles selection. Its bundle uses the BlenderCLI icon and identifier and registers no document types.

- **12 December 2026** — imported [Blender revision 233c5ae4e04cfa9c524bfba48445c7da0dc79cd1](https://projects.blender.org/blender/blender/commit/233c5ae4e04cfa9c524bfba48445c7da0dc79cd1). The initial snapshot is commit 24c1d26d. The fork removed interactive window backends, desktop integrations and related assets. Changes include command dispatch, background startup, file probing, the embedded Python command module, JSON Lines processing, checkpoints, preview rendering and automatic Cycles device selection.
- **13 December 2026** — packaged the direct Python entry point, additional modeling commands, Windows terminal-cube icon, build profiles and release checks. The icon was generated with OpenAI image generation for this project and is included under the distribution terms. The upstream Blender logo is not the application's icon.
- **13 December 2026** — v0.2.0 adds the agent guide, procedural shape and constraint tools, surface editing and measurement, and a reproducible vehicle example. This release also changes Windows runtime selection and shader storage. See the [surface guide](cli/SURFACES.md) and [Windows library review](cli/LIBRARIES.md).
- Run `git diff 24c1d26d..HEAD` in a full checkout for the file-level changes. The release ZIPs carry the commit ID in `REVISION.txt`.

## Licenses and redistribution

For v0.4.0, download [BlenderCLI-v0.4.0-source.zip](https://github.com/SamG-Coder/BlenderCLI/releases/download/v0.4.0/BlenderCLI-v0.4.0-source.zip) for all three platforms. It includes the Mac changes. No separate patch is required. Each runtime's `REVISION.txt` identifies the release source, original native build and SHA-256 of the archive used to stage it. See [release checks](cli/README.md#release-checks) for the packaging procedure.

The [v0.3.0 release](https://github.com/SamG-Coder/BlenderCLI/releases/tag/v0.3.0) includes the Windows and Linux source in `BlenderCLI-v0.3.0-source.zip`. To reproduce the Mac build, also download `BlenderCLI-v0.3.0-macos-arm64-source-patch.zip` and follow its `BUILD-MACOS.txt`. The changes are already in the current checkout. The Linux archive includes `BUILD-LINUX.txt`. The dependency notices are in `license/license.md` on Linux and `licenses/license.md` on macOS. See [native builds](cli/PLATFORMS.md) for the dependency revisions and packaging steps.

The combined executable is distributed under GPL version 3. Source files keep their individual SPDX identifiers, including GPL-2.0-or-later for much of Blender and Apache-2.0 for Cycles. The [license texts](doc/license/) include the older GPL for those source files. Preserve component copyright notices, terms, attribution and warranty disclaimers. The upstream dependency inventory is [release/license/license.md](https://github.com/SamG-Coder/BlenderCLI/blob/main/release/license/license.md) in source and `license/license.md` in the Windows archive. It includes Python, NumPy, OpenImageIO, OpenColorIO, USD, FFmpeg and other dependencies. The inventory covers optional upstream configurations as well as installed libraries.

The [release page](https://github.com/SamG-Coder/BlenderCLI/releases) provides the matching **source ZIP** next to each Windows build at no additional charge. Use the explicitly named source ZIP for materialized LFS data. It contains the modified source, required assets, scripts, build instructions and patches. The GitHub-generated archives may contain LFS pointers. The external dependency source locations, versions and hashes are in [versions.cmake](https://github.com/SamG-Coder/BlenderCLI/blob/main/build_files/build_environment/cmake/versions.cmake). Corresponding build recipes and patches are under `build_files/build_environment`. The prebuilt [Windows dependency checkout](https://projects.blender.org/blender/lib-windows_x64/commit/877c39f494ea17402a1d9ce8cc078bddb754cc74) is pinned in `cli/prepare.ps1`. Build tools and the NVIDIA CUDA toolkit and OptiX SDK are obtained separately. No NVIDIA SDK installer or driver is included.

If redistributing a modified build, identify the changes and dates, preserve the notices and license terms and provide the corresponding source for the build you distribute, including its build scripts. Keep the source available alongside any hosted binary. Check new dependencies and assets before adding them. Optional local projects and development scenes are outside this release.

[Blender license information](https://www.blender.org/about/license/) · [Blender FAQ](https://www.blender.org/support/faq/) · [GPL version 3, sections 4–6](https://opensource.org/license/gpl-3.0)
